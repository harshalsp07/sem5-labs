WITH w AS (
    SELECT cust_id, order_date,
           LEAD(order_date) OVER (PARTITION BY cust_id ORDER BY order_date) AS nxt
    FROM orders
)

SELECT c.cust_id,c.name,COUNT(c.cust_id) as num_orders,
CASE WHEN  CAST(JULIANDAY(w.nxt) - JULIANDAY(o.order_date) AS INTEGER) > 2 THEN CAST(JULIANDAY(w.nxt) - JULIANDAY(w.order_date) AS INTEGER) ELSE NULL END AS gap
FROM customers c
LEFT JOIN orders o ON c.cust_id = o.cust_id AND o.status = 'completed'
LEFT JOIN w ON w.cust_id = c.cust_id
GROUP BY c.cust_id , c.name
ORDER BY gap DESC ;

