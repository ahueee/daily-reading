-- 90 天點擊明細（每天自動刪除更舊的）
CREATE TABLE IF NOT EXISTS clicks (
  date TEXT NOT NULL, url TEXT NOT NULL, source TEXT, tag TEXT, slot TEXT,
  ts TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY (date, url)
);
-- 長期分數：每個來源 × 分類被點過幾次
CREATE TABLE IF NOT EXISTS scores (
  source TEXT NOT NULL, tag TEXT NOT NULL, clicks INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (source, tag)
);
-- 點過的文章（給「過去的推薦」顯示用，只有日期與網址）
CREATE TABLE IF NOT EXISTS kept (
  date TEXT NOT NULL, url TEXT NOT NULL, PRIMARY KEY (date, url)
);
