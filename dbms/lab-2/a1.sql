
SELECT i.id , i.name, COALESCE(COUNT(st.id),0) AS dist_student
FROM instructor i 
LEFT JOIN teaches t ON i.id = t.id 
LEFT JOIN course c ON c.course_id = t.course_id
LEFT JOIN section s ON s.course_id = t.course_id
LEFT JOIN takes tk ON tk.course_id = tk.course_id 
LEFT JOIN student st ON st.id = tk.id AND c.course_id = tk.course_id AND s.sec_id = tk.sec_id AND s.semester = tk.semester
GROUP BY i.id; 
