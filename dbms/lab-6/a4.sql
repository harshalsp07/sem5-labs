SELECT 
    u.user_id,
    u.name,
    u.subscription_tier,
    SUM(w.watch_time_minutes) AS total_watch_time_mins,
    COUNT(DISTINCT w.content_id) AS titles_watched_count,
    ROUND(AVG(w.watch_time_minutes), 1) AS avg_session_duration,
    CASE 
        WHEN SUM(w.watch_time_minutes) >= 350 THEN 'Power Viewer'
        WHEN SUM(w.watch_time_minutes) >= 150 THEN 'Regular Viewer'
        ELSE 'Light Viewer'
    END AS engagement_category
FROM users u
JOIN watch_history w ON u.user_id = w.user_id
GROUP BY u.user_id, u.name, u.subscription_tier
HAVING COUNT(DISTINCT w.content_id) >= 2
ORDER BY total_watch_time_mins DESC;


