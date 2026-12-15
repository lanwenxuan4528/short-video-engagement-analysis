-- result: quality
-- 检查随机标志、时长、互动标签和候选重复键。等时记录仅标记。
SELECT COUNT(*) AS raw_n, COUNT(DISTINCT user_id) AS users,
       COUNT(DISTINCT video_id) AS videos,
       MIN(`date`) AS first_date, MAX(`date`) AS last_date,
       SUM(CASE WHEN is_rand <> 1 THEN 1 ELSE 0 END) AS nonrandom,
       SUM(CASE WHEN duration_ms <= 0 THEN 1 ELSE 0 END) AS nonpositive_duration,
       SUM(CASE WHEN play_time_ms < 0 THEN 1 ELSE 0 END) AS negative_play,
       SUM(CASE WHEN play_time_ms = 0 THEN 1 ELSE 0 END) AS zero_play,
       SUM(CASE WHEN duration_ms > 0 AND play_time_ms > duration_ms
                THEN 1 ELSE 0 END) AS exceeds_duration,
       SUM(CASE WHEN is_like NOT IN (0, 1) OR is_comment NOT IN (0, 1)
                  OR is_follow NOT IN (0, 1) OR is_forward NOT IN (0, 1)
                THEN 1 ELSE 0 END) AS invalid_action,
       COUNT(*) - COUNT(DISTINCT CONCAT_WS(':',user_id,video_id,time_ms,tab))
         AS repeated_candidate_key,
       (SELECT COUNT(*) FROM eligible_exposure) AS eligible_n
FROM random_exposure;

-- result: import_manifest
-- 将数据库版本与原始文件内容绑定。
SELECT source_name, source_sha256, records, imported_at FROM import_manifest;
