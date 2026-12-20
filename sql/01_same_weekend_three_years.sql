-- Do riders follow the blossoms or the calendar?
-- Share of the city's rides that start within 2 km of the Jefferson Memorial, weekend by weekend.
-- In 2024 the trees peaked on 17 March, about ten days earlier than in 2025 and 2026.
SELECT w.position                                                                     AS weekend,
       MAX(CASE WHEN w.year = 2024 THEN share END)                                    AS y2024,
       MAX(CASE WHEN w.year = 2025 THEN share END)                                    AS y2025,
       MAX(CASE WHEN w.year = 2026 THEN share END)                                    AS y2026
FROM (
    SELECT d.year, d.position,
           ROUND(100.0 * SUM(b.station IS NOT NULL) / COUNT(*), 1) AS share
    FROM trips t
    JOIN weekends d ON d.day = t.start_day
    LEFT JOIN basin_stations b ON b.station = t.start_station AND b.year = d.year
    GROUP BY d.year, d.position
) w
GROUP BY w.position
ORDER BY w.position;
