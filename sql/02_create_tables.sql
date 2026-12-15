USE kuairand_analysis;

-- 一行对应发布文件中的一条日志。保留完整字段和原始顺序。
CREATE TABLE IF NOT EXISTS random_exposure (
    source_row INT UNSIGNED NOT NULL PRIMARY KEY,
    user_id INT UNSIGNED NOT NULL,
    video_id INT UNSIGNED NOT NULL,
    `date` INT UNSIGNED NOT NULL,
    hourmin SMALLINT UNSIGNED NOT NULL,
    time_ms BIGINT UNSIGNED NOT NULL,
    is_click TINYINT NOT NULL,
    is_like TINYINT NOT NULL,
    is_follow TINYINT NOT NULL,
    is_comment TINYINT NOT NULL,
    is_forward TINYINT NOT NULL,
    is_hate TINYINT NOT NULL,
    long_view TINYINT NOT NULL,
    play_time_ms INT NOT NULL,
    duration_ms INT NOT NULL,
    profile_stay_time BIGINT NOT NULL,
    comment_stay_time BIGINT NOT NULL,
    is_profile_enter TINYINT NOT NULL,
    is_rand TINYINT NOT NULL,
    tab SMALLINT NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS import_manifest (
    id TINYINT PRIMARY KEY,
    source_name VARCHAR(255) NOT NULL,
    source_sha256 CHAR(64) NOT NULL,
    records INT UNSIGNED NOT NULL,
    imported_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 核心分析保留全部合格随机曝光，含 0 播放和超过视频长度的日志。
CREATE OR REPLACE VIEW eligible_exposure AS
SELECT *, CASE WHEN is_like + is_comment + is_follow + is_forward > 0
               THEN 1 ELSE 0 END AS any_action
FROM random_exposure
WHERE is_rand = 1 AND play_time_ms >= 0
  AND is_like IN (0, 1) AND is_comment IN (0, 1)
  AND is_follow IN (0, 1) AND is_forward IN (0, 1);
