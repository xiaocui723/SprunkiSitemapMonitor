CREATE TABLE IF NOT EXISTS sitemap_urls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,  -- 自增ID作为主键
    url TEXT NOT NULL,                     -- URL
    domain TEXT NOT NULL,                  -- 域名，例如: example.com
    path TEXT NOT NULL,                    -- URL 的路由
    is_collected BOOLEAN DEFAULT 0,        -- 是否已采集
    last_collected TIMESTAMP,             -- 最后采集时间
    first_discovered TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- 首次发现时间
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,      -- 最后更新时间
    active BOOLEAN DEFAULT 1,              -- 标记 URL 是否仍然有效
    UNIQUE(domain, path)                   -- domain和path组合必须唯一
);

-- 创建domain和path的组合索引，用于组合查询
CREATE INDEX IF NOT EXISTS idx_domain_path ON sitemap_urls(domain, path);

-- 创建path单独索引，用于path的独立查询
CREATE INDEX IF NOT EXISTS idx_path ON sitemap_urls(path);

-- 创建最后更新时间索引
CREATE INDEX IF NOT EXISTS idx_sitemap_last_updated ON sitemap_urls(last_updated);