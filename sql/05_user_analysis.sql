-- result: user_distribution
-- 每用户曝光数分布。按原始曝光数统计用户频数，不输出用户标识。
WITH per_user AS (
    SELECT user_id, COUNT(*) AS exposures, SUM(any_action) AS actions
    FROM eligible_exposure GROUP BY user_id
)
SELECT exposures, COUNT(*) AS users,
       SUM(CASE WHEN actions > 0 THEN 1 ELSE 0 END) AS engaged_users
FROM per_user GROUP BY exposures ORDER BY exposures;
