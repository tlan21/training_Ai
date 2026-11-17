# AI-33 sources (fetched 2026-11-17)

- Mr.HiSum: https://github.com/MRHiSum/MR.HiSum (NeurIPS 2023, CC BY 4.0). metadata.csv from the README Google Drive link (id 1GhUSEzPif5h2sUtHsSK9zn4qlEqeKcgY), 31,892 rows (video_id,yt8m_file,random_id,youtube_id,duration,views,labels).
- YouTube-8M vocabulary: https://research.google.com/youtube8m/csv/2/vocabulary.csv (3,862 labels; Vertical1 used for the news group).
- Labels: YouTube Most Replayed via yt-dlp info.json field heatmap (same signal as dataset/crawler.py). mr_hisum.h5 not used.
- Pool profile: News 307, Law & Government 510, People & Society 265 videos (Vertical1); Association football 723; duration 121-300 s.
- Checked: only 2/30 AI-32 Vietnamese news videos expose heatmap (low views) -> Most Replayed cannot label our own news.
- Rejected: QVHighlights (query-conditioned saliency, CC BY-NC-SA); no Vietnamese video-highlight dataset found.
