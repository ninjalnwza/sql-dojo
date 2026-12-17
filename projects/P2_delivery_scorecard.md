# Project 2: Delivery scorecard

**Start after Level 4.** Skills: CTEs, aggregate-before-join, conditional aggregation, anti-joins, defining a business rule. About 2 hours.

## The request

> "Sales says customers in the Americas keep getting late deliveries. Give me a scorecard: how bad, who, and is it about the customer or about what they buy?" (Operations manager)

## First: define "on time"

Write your definition as a comment at the top of your file before any SQL. The reference uses: *an order is on time when its last shipment date is on or before the due date; only fully shipped orders are scored.* Other definitions are defensible (first shipment, line fill rate). What matters is that you choose one, state it and apply it everywhere.

## Steps

1. **Can you trust `status`?** Compare each order's status with what its shipments say (no shipment / partly shipped / fully shipped). Count the combinations.
2. **By region.** On-time delivery % for fully shipped orders.
3. **By customer.** For customers with at least 20 fully shipped orders: orders, OTD %, average days late when late, revenue. Show the worst five.
4. **Customer or product?** OTD % by product family for all customers, and again with the three worst customers removed. What changes?
5. **Trend.** OTD % by due month. Look hard at the last month before you believe it.
6. **Backlog.** On 2026-06-30: orders not cancelled, not fully shipped, already past due. Count, units outstanding and value outstanding by region.

## Checkpoints

- Step 1: 12 orders are 'Open' although fully shipped. So "fully shipped" must come from the shipments, not from `status`. There are 1,515 fully shipped orders.
- Step 2: Americas 74.0%, APAC 83.8%, EMEA 88.4%.
- Step 3: the two worst customers are near 33% on time. One of them is not in the Americas.
- Step 4: RF is the worst family at 73.2%, and it stays worst after removing the three worst customers.
- Step 5: the last due month shows 100%. That is not good news: only orders that shipped early can be fully shipped already. This is survivorship bias; exclude periods that are not finished.
- Step 6: 4 orders, 11,000 units outstanding.

## Deliver

`projects/my_work/P2.sql` plus a half-page note answering the manager's three questions, with one recommendation. State the definition of "on time" in the first line.

## Review yourself

- Did any query join `orders` straight to `shipments` and then sum `qty_ordered` or count orders? Check the order count against step 1.
- Is every denominator the set you think it is (all orders, shipped orders, late orders)?
- Could someone rerun your file top to bottom and get your numbers?

## Stretch

- An order's lots: does the date its first lot was created predict lateness? (Join `lots` on `order_id`; aggregate lots per order first.)
- Rebuild the scorecard with "on time = first shipment on or before due date". Which customers change the most?

Reference: `projects/solutions/P2_delivery_scorecard_solution.sql`.
