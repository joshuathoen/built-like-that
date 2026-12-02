# Installed skills (project-local)
- yt-audit, yt-chapters, yt-comment, yt-edit, yt-package, yt-plan, yt-retention, yt-script, yt-seo, yt-shorts, yt-viral
  from github.com/Jakeschincariol/youtube-agent-skill @ a2feb21 (MIT). Reviewed 2026-11-07: Python tools are offline (stdlib only, read local files).
- youtube (claude-youtube) from github.com/AgriciDaniel/claude-youtube @ 84c3fa6 (MIT).
  Copied skills/claude-youtube/ directly instead of install.sh (which installs globally to ~/.claude/skills/youtube).
  execution/*.py call the YouTube Data API / yt-dlp and only work with YOUTUBE_API_KEY - not configured. No DataForSEO.
