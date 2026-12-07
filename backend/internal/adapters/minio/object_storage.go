package minio

import (
	"context"
	"fmt"
	miniosdk "github.com/minio/minio-go/v7"
	"github.com/minio/minio-go/v7/pkg/credentials"
	"io"
	"strings"
	"time"
	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/startup"
)

type Client struct{ internal, public *miniosdk.Client }

func New(ctx context.Context, endpoint, publicEndpoint, access, secret string) (*Client, error) {
	options := &miniosdk.Options{Creds: credentials.NewStaticV4(access, secret, ""), Region: "us-east-1"}
	internal, err := miniosdk.New(endpoint, options)
	if err != nil {
		return nil, err
	}
	public, err := miniosdk.New(publicEndpoint, options)
	if err != nil {
		return nil, err
	}
	for _, bucket := range []string{"raw-videos", "clips", "thumbnails"} {
		if err := startup.Wait(ctx, "MinIO "+bucket, func(probe context.Context) error {
			exists, err := internal.BucketExists(probe, bucket)
			if err != nil || exists {
				return err
			}
			return internal.MakeBucket(probe, bucket, miniosdk.MakeBucketOptions{})
		}); err != nil {
			return nil, err
		}
	}
	return &Client{internal: internal, public: public}, nil
}
func (c *Client) PutStream(ctx context.Context, bucket, key string, reader io.Reader, size int64, contentType string) (string, error) {
	_, err := c.internal.PutObject(ctx, bucket, key, reader, size, miniosdk.PutObjectOptions{ContentType: contentType, PartSize: 8 * 1024 * 1024, NumThreads: 1})
	return bucket + "/" + key, err
}
func (c *Client) GetPresigned(ctx context.Context, bucket, key string, ttl time.Duration) (string, error) {
	if ctx == nil {
		ctx = context.Background()
	}
	url, err := c.public.PresignedGetObject(ctx, bucket, strings.TrimPrefix(key, bucket+"/"), ttl, nil)
	if err != nil {
		return "", err
	}
	return url.String(), nil
}
// PresignUpload — INT-68: browser POSTs the file straight to MinIO (never through the Next proxy or the gateway).
// The signed policy pins the key, a video/* Content-Type and the size range, so MinIO itself rejects larger files.
func (c *Client) PresignUpload(ctx context.Context, bucket, key string, maxBytes int64, ttl time.Duration) (string, map[string]string, error) {
	policy := miniosdk.NewPostPolicy()
	for _, err := range []error{policy.SetBucket(bucket), policy.SetKey(key), policy.SetExpires(time.Now().UTC().Add(ttl)),
		policy.SetContentTypeStartsWith("video/"), policy.SetContentLengthRange(1, maxBytes)} {
		if err != nil {
			return "", nil, err
		}
	}
	url, fields, err := c.public.PresignedPostPolicy(ctx, policy)
	if err != nil {
		return "", nil, err
	}
	return url.String(), fields, nil
}

// ObjectSize returns the stored size; domain.ErrNotFound when the object does not exist.
func (c *Client) ObjectSize(ctx context.Context, bucket, key string) (int64, error) {
	info, err := c.internal.StatObject(ctx, bucket, key, miniosdk.StatObjectOptions{})
	if err != nil {
		if miniosdk.ToErrorResponse(err).Code == "NoSuchKey" {
			return 0, domain.ErrNotFound
		}
		return 0, err
	}
	return info.Size, nil
}

func (c *Client) GetObject(ctx context.Context, bucket, key string) (io.ReadCloser, error) {
	obj, err := c.internal.GetObject(ctx, bucket, key, miniosdk.GetObjectOptions{})
	if err != nil {
		return nil, err
	}
	if _, err := obj.Stat(); err != nil {
		_ = obj.Close()
		return nil, err
	}
	return obj, nil
}
func (c *Client) Delete(ctx context.Context, bucket, key string) error {
	return c.internal.RemoveObject(ctx, bucket, key, miniosdk.RemoveObjectOptions{})
}

func (c *Client) DeletePrefix(ctx context.Context, bucket, prefix string) error {
	for item := range c.internal.ListObjects(ctx, bucket, miniosdk.ListObjectsOptions{Prefix: prefix, Recursive: true}) {
		if item.Err != nil {
			return item.Err
		}
		if err := c.Delete(ctx, bucket, item.Key); err != nil {
			return err
		}
	}
	return nil
}
func (c *Client) Health(ctx context.Context) error {
	for _, bucket := range []string{"raw-videos", "clips", "thumbnails"} {
		exists, err := c.internal.BucketExists(ctx, bucket)
		if err != nil {
			return err
		}
		if !exists {
			return fmt.Errorf("Missing MinIO bucket %s", bucket)
		}
	}
	return nil
}

func (c *Client) Usage(ctx context.Context) (*domain.StorageUsage, error) {
	usage := &domain.StorageUsage{Buckets: []domain.BucketUsage{}}
	for _, name := range []string{"raw-videos", "clips", "thumbnails"} {
		bucket := domain.BucketUsage{Name: name}
		for object := range c.internal.ListObjects(ctx, name, miniosdk.ListObjectsOptions{Recursive: true}) {
			if object.Err != nil {
				return nil, object.Err
			}
			bucket.Objects++
			bucket.Bytes += object.Size
		}
		if err := ctx.Err(); err != nil {
			return nil, err
		}
		usage.TotalBytes += bucket.Bytes
		usage.Buckets = append(usage.Buckets, bucket)
	}
	return usage, nil
}
