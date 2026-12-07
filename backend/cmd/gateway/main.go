package main

import (
	"context"
	"log"
	"net/http"
	"time"

	"github.com/gin-gonic/gin"

	"traning_ai/backend/internal/adapters/aihttp"
	"traning_ai/backend/internal/adapters/kafka"
	"traning_ai/backend/internal/adapters/milvus"
	"traning_ai/backend/internal/adapters/minio"
	"traning_ai/backend/internal/adapters/mongo"
	"traning_ai/backend/internal/adapters/pg"
	"traning_ai/backend/internal/adapters/redis"
	"traning_ai/backend/internal/auth"
	"traning_ai/backend/internal/config"
	"traning_ai/backend/internal/gen"
	"traning_ai/backend/internal/handlers"
	"traning_ai/backend/internal/handlers/cms"
	"traning_ai/backend/internal/mocks"
	"traning_ai/backend/internal/startup"
	"traning_ai/backend/internal/userhighlight"
)

func main() {
	cfg := config.Load()
	jwtSvc := auth.NewJWT(cfg.JWTSecret)

	ctx := context.Background()
	db, err := pg.New(ctx, cfg.PostgresDSN)
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	documents, err := mongo.New(ctx, cfg.MongoURI, cfg.MongoDB)
	if err != nil {
		log.Fatal(err)
	}
	objectStorage, err := minio.New(ctx, cfg.MinioEndpoint, cfg.MinioPublicEndpoint, cfg.MinioAccess, cfg.MinioSecret)
	if err != nil {
		log.Fatal(err)
	}
	cache, err := redis.New(ctx, cfg.RedisAddr)
	if err != nil {
		log.Fatal(err)
	}
	userRepo := &pg.UserRepo{DB: db, DataOrigin: cfg.ProductDataOrigin}
	sessionRepo := &pg.SessionRepo{DB: db}
	vectorStore := milvus.NewFrames("http://"+cfg.MilvusHost+":"+cfg.MilvusPort, mocks.NewVectorStoreMem())
	categoryRepo := &pg.CategoryRepo{DB: db}
	interactionRepo := &pg.InteractionRepo{DB: db}
	videoRepo := &pg.VideoRepo{DB: db, DataOrigin: cfg.ProductDataOrigin}
	clipRepo := &pg.ClipRepo{DB: db}
	jobRepo := &pg.JobRepo{DB: db}
	analysisStore := &mongo.AnalysisStore{Collection: documents.Collection("video_analyses")}
	subtitleStore := &mongo.SubtitleStore{Collection: documents.Collection("subtitles")}
	eventBus := kafka.New(cfg.KafkaBrokers)
	aiClient := aihttp.New(cfg.AIBaseURL, cfg.AIServiceKey)
	aiClient.AllowStub = cfg.AIAllowStub
	if err := startup.Wait(ctx, "AI HTTP health", func(probe context.Context) error {
		health, err := aiClient.Health(probe)
		if err == nil {
			log.Printf("AI health: stub_mode=%t models_loaded=%v", health.StubMode, health.ModelsLoaded)
		}
		return err
	}); err != nil {
		log.Fatal(err)
	}
	notificationRepo := &pg.NotificationRepo{DB: db}
	// INT-68: personal highlights from private uploads; expired ones are purged hourly.
	highlightSvc := &userhighlight.Service{Highlights: &pg.UserHighlightRepo{DB: db}, Videos: videoRepo, Jobs: jobRepo, Clips: clipRepo,
		Analyses: analysisStore, Subs: subtitleStore, Storage: objectStorage, Bus: eventBus}
	wirePipeline(videoRepo, jobRepo, clipRepo, analysisStore, subtitleStore, aiClient, eventBus, objectStorage, vectorStore, &pg.SettingsRepo{DB: db}, categoryRepo, notificationRepo, highlightSvc.Compile)
	go func() {
		for ; ; time.Sleep(time.Hour) {
			highlightSvc.Sweep(context.Background(), time.Now())
		}
	}()

	resetRepo := mocks.NewPasswordResetRepoMem()
	authSvc := auth.NewWithResets(userRepo, sessionRepo, resetRepo, jwtSvc).WithSettings(&pg.SettingsRepo{DB: db})
	authH := handlers.NewAuthHandlers(authSvc, userRepo, &pg.PreferenceRepo{DB: db}, categoryRepo, interactionRepo, objectStorage)
	// D18: use product popularity for MVP; enable the recommender after the v2 production gate.
	contentH := handlers.NewContentHandlers(videoRepo, clipRepo, categoryRepo, interactionRepo, analysisStore, subtitleStore, cache, nil, objectStorage)
	searchH := handlers.NewSearchHandlers(videoRepo, subtitleStore, cache, aiClient, clipRepo, objectStorage, vectorStore)
	interH := handlers.NewInteractionHandlers(interactionRepo)

	videoCMS := cms.NewVideoHandlers(videoRepo, jobRepo, analysisStore, subtitleStore, vectorStore, cache, eventBus, objectStorage, aiClient, clipRepo).WithSettings(&pg.SettingsRepo{DB: db})
	jobCMS := cms.NewJobHandlers(jobRepo, eventBus, videoRepo).WithStorage(objectStorage)
	clipCMS := cms.NewClipHandlers(clipRepo, videoRepo, eventBus, cache, analysisStore, objectStorage)
	catCMS := cms.NewCategoryHandlers(categoryRepo, cache)
	userCMS := cms.NewUserHandlers(userRepo)
	sysCMS := cms.NewSystemHandlers(aiClient, &pg.SettingsRepo{DB: db}).WithOverview(&pg.CMSRepo{DB: db}, objectStorage, cache)

	r := gin.New()
	r.Use(gin.Recovery(), handlers.CORS())
	r.NoRoute(handlers.NotFound())

	r.GET("/healthz", func(c *gin.Context) {
		ctx, cancel := context.WithTimeout(c.Request.Context(), 5*time.Second)
		defer cancel()
		deps := gin.H{}
		status := http.StatusOK
		for name, probe := range map[string]func(context.Context) error{"milvus": vectorStore.Health, "minio": objectStorage.Health} {
			if err := probe(ctx); err != nil {
				deps[name] = "unavailable"
				status = 503
				log.Printf("health %s: %v", name, err)
			} else {
				deps[name] = "ok"
			}
		}
		state := "ok"
		if status != 200 {
			state = "degraded"
		}
		c.JSON(status, gin.H{"status": state, "dependencies": deps})
	})
	r.GET("/openapi.json", func(c *gin.Context) {
		swagger, err := gen.GetSwagger()
		if err != nil {
			handlers.InternalError(c, http.StatusInternalServerError, "SPEC_ERROR", "OpenAPI spec unavailable", err)
			return
		}
		c.JSON(http.StatusOK, swagger)
	})

	api := r.Group("/api")

	// --- auth public (no JWT) ---
	api.POST("/auth/register", authH.Register)
	api.POST("/auth/login", authH.Login)
	api.POST("/auth/refresh", authH.Refresh)
	api.POST("/auth/forgot-password", authH.ForgotPassword)
	api.POST("/auth/reset-password", authH.ResetPassword)

	// --- protected (JWT) ---
	protected := api.Group("")
	protected.Use(handlers.RequireAuth(jwtSvc))
	protected.POST("/auth/logout", authH.Logout)
	protected.GET("/users/me", authH.GetMe)
	protected.PUT("/users/me", authH.UpdateMe)
	protected.PUT("/users/me/preferences", authH.UpdatePreferences)
	protected.GET("/users/me/history", authH.History)
	protected.GET("/users/me/likes", authH.Likes)

	// --- INT-61 (0.13.0) personal library: state only; user_interactions events are kept ---
	libraryH := handlers.NewLibraryHandlers(&pg.LibraryRepo{DB: db}, interactionRepo, objectStorage)
	protected.PUT("/users/me/likes/:clip_id", libraryH.Like)
	protected.DELETE("/users/me/likes/:clip_id", libraryH.Unlike)
	protected.GET("/users/me/saved", libraryH.Saved)
	protected.PUT("/users/me/saved/:clip_id", libraryH.Save)
	protected.DELETE("/users/me/saved/:clip_id", libraryH.Unsave)
	protected.GET("/users/me/clip-states", libraryH.ClipStates)
	protected.DELETE("/users/me/history", libraryH.ClearHistory)
	protected.DELETE("/users/me/history/:clip_id", libraryH.HideHistory)
	protected.GET("/users/me/lists", libraryH.Lists)
	protected.POST("/users/me/lists", libraryH.CreateList)
	protected.PATCH("/users/me/lists/:list_id", libraryH.RenameList)
	protected.DELETE("/users/me/lists/:list_id", libraryH.DeleteList)
	protected.GET("/users/me/lists/:list_id/items", libraryH.ListItems)
	protected.PUT("/users/me/lists/:list_id/items/:clip_id", libraryH.AddListItem)
	protected.DELETE("/users/me/lists/:list_id/items/:clip_id", libraryH.RemoveListItem)

	// --- INT-62 (0.14.0) in-app notifications, filled by the Kafka consumer gateway-notifications (clip.published) ---
	notificationsH := handlers.NewNotificationHandlers(notificationRepo, objectStorage)
	protected.GET("/users/me/notifications", notificationsH.List)
	protected.POST("/users/me/notifications/read", notificationsH.MarkRead)

	// --- INT-68 (0.18.0) Client assistant: personal highlights from private uploads (direct browser → MinIO upload) ---
	highlightsH := handlers.NewUserHighlightHandlers(highlightSvc, objectStorage)
	protected.GET("/users/me/highlights", highlightsH.List)
	protected.POST("/users/me/highlights", highlightsH.Create)
	protected.GET("/users/me/highlights/:id", highlightsH.Get)
	protected.DELETE("/users/me/highlights/:id", highlightsH.Delete)
	protected.POST("/users/me/highlights/:id/start", highlightsH.Start)

	// --- T2.5.1 content (real) ---
	protected.GET("/feed", contentH.Feed)
	protected.GET("/videos", contentH.ListVideos)
	protected.GET("/videos/:id", contentH.GetVideo)
	protected.GET("/videos/:id/analysis", contentH.GetVideoAnalysis)
	protected.GET("/videos/:id/subtitles", contentH.GetVideoSubtitles)
	protected.GET("/clips/:id", contentH.GetClip)
	protected.GET("/categories", contentH.ListCategories)

	// --- T2.5.2 search + interactions (real) ---
	protected.POST("/search/visual", searchH.Visual)
	protected.GET("/search", searchH.Text)
	protected.POST("/interactions", interH.Create)

	// --- T2.5.3 CMS (admin|editor) ---
	cmsGroup := protected.Group("/cms")
	cmsGroup.Use(handlers.RequireRole(string("admin"), string("editor")))
	cmsGroup.POST("/videos", videoCMS.Create)
	cmsGroup.GET("/videos", videoCMS.List)
	cmsGroup.GET("/videos/:id", videoCMS.Get)
	cmsGroup.PUT("/videos/:id", videoCMS.UpdateMetadata)
	cmsGroup.DELETE("/videos/:id", videoCMS.Delete)
	cmsGroup.GET("/videos/:id/analysis", videoCMS.GetAnalysis)
	cmsGroup.PUT("/videos/:id/analysis", videoCMS.ReviewHighlights)
	cmsGroup.POST("/videos/:id/summary/regenerate", videoCMS.RegenerateSummary)
	cmsGroup.PUT("/videos/:id/category", videoCMS.SetCategory)
	cmsGroup.PUT("/videos/:id/summary", videoCMS.SetSummary)
	cmsGroup.POST("/videos/:id/summary/approve", videoCMS.ApproveSummary)
	cmsGroup.PUT("/videos/:id/subtitles", videoCMS.UpdateSubtitles)

	cmsGroup.GET("/jobs", jobCMS.List)
	cmsGroup.GET("/jobs/:id", jobCMS.Get)
	cmsGroup.POST("/jobs/:id/retry", jobCMS.Retry)
	cmsGroup.POST("/jobs/:id/cancel", jobCMS.Cancel)

	cmsGroup.GET("/settings", sysCMS.GetSettings)
	cmsGroup.PUT("/settings", sysCMS.UpdateSettings)
	cmsGroup.GET("/system/health", sysCMS.Health)

	cmsGroup.POST("/clips", clipCMS.Create)
	cmsGroup.GET("/clips", clipCMS.List)
	cmsGroup.PUT("/clips/:id", clipCMS.Update)
	cmsGroup.DELETE("/clips/:id", clipCMS.Delete)
	cmsGroup.POST("/clips/:id/publish", clipCMS.Publish)

	cmsGroup.GET("/categories", catCMS.List)
	cmsGroup.POST("/categories", catCMS.Create)
	cmsGroup.PUT("/categories/:id", catCMS.Update)
	cmsGroup.DELETE("/categories/:id", catCMS.Delete)

	// INT-59: own account (every CMS account); user management admin-only, checked here (403).
	accountCMS := cms.NewAccountHandlers(authSvc)
	cmsGroup.POST("/me/password", accountCMS.ChangePassword)
	cmsGroup.POST("/me/sessions/revoke-others", accountCMS.RevokeOtherSessions)
	// INT-64 (0.15.0): bulk-approve AI category suggestions + CMS bell seen snapshot
	categoryApplyCMS := cms.NewCategoryApplyHandlers(&pg.CMSAlertsRepo{DB: db}, videoRepo, analysisStore, categoryRepo)
	cmsGroup.POST("/videos/apply-category-suggestions", categoryApplyCMS.ApplySuggestions)
	cmsGroup.GET("/me/alerts-seen", categoryApplyCMS.GetSeen)
	cmsGroup.PUT("/me/alerts-seen", categoryApplyCMS.PutSeen)
	adminCMS := cmsGroup.Group("", handlers.RequireRole(string("admin")))
	adminCMS.GET("/users", userCMS.List)
	adminCMS.POST("/users/:id/password", accountCMS.ResetUserPassword)

	log.Printf("gateway :%s (PostgreSQL/Mongo/MinIO/Kafka/Redis) → AI %s", cfg.Port, cfg.AIBaseURL)
	if err := r.Run(":" + cfg.Port); err != nil {
		log.Fatal(err)
	}
}
