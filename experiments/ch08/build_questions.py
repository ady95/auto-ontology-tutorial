"""8장 통제 실험 질문셋(questions.json)을 만든다. 질문과 정답 SQL의 원본은 이 파일이다.

    python build_questions.py   # → questions.json

유형 6가지 × 10문항 = 60문항.
  simple_join / complex_join / aggregation : 스키마만으로 풀 수 있는 질문
  ambiguous_term / business_rule           : business_definitions.md의 정의가 있어야 맞는 질문
  unanswerable                              : DB에 근거가 없어 답하지 않아야 하는 질문 (sql = None)
모든 질문은 출력 컬럼을 문장에 명시한다 (9-3의 출력 컬럼 문제를 피하기 위해).
"""

from __future__ import annotations

import json
import os

REV = "SUM(il.quantity * il.unitprice)"

Q: list[tuple[str, str, str | None, str | None]] = [
    # ---------------- simple_join ----------------
    ("simple_join", "List every stock item that has a color, with its color. Return stock item name and color name.",
     "SELECT si.stockitemname, c.colorname FROM warehouse.stockitems si JOIN warehouse.colors c ON c.colorid = si.colorid", None),
    ("simple_join", "List the stock items and quantities on the order lines of order 1000. Return stock item name and quantity.",
     "SELECT si.stockitemname, ol.quantity FROM sales.orderlines ol JOIN warehouse.stockitems si ON si.stockitemid = ol.stockitemid WHERE ol.orderid = 1000", None),
    ("simple_join", "List the customers in the 'Supermarket' customer category. Return customer name.",
     "SELECT c.customername FROM sales.customers c JOIN sales.customercategories cc ON cc.customercategoryid = c.customercategoryid WHERE cc.customercategoryname = 'Supermarket'", None),
    ("simple_join", "Who is the salesperson on invoice 5000? Return the salesperson's full name.",
     "SELECT p.fullname FROM sales.invoices i JOIN application.people p ON p.personid = i.salespersonpersonid WHERE i.invoiceid = 5000", None),
    ("simple_join", "How many cities are recorded in the state province 'Alaska'? Return the count.",
     "SELECT COUNT(*) FROM application.cities ci JOIN application.stateprovinces sp ON sp.stateprovinceid = ci.stateprovinceid WHERE sp.stateprovincename = 'Alaska'", None),
    ("simple_join", "Which supplier supplies the stock item 'USB food flash drive - sushi roll'? Return supplier name.",
     "SELECT s.suppliername FROM warehouse.stockitems si JOIN purchasing.suppliers s ON s.supplierid = si.supplierid WHERE si.stockitemname = 'USB food flash drive - sushi roll'", None),
    ("simple_join", "List the suppliers that have a delivery method, with that method. Return supplier name and delivery method name.",
     "SELECT s.suppliername, dm.deliverymethodname FROM purchasing.suppliers s JOIN application.deliverymethods dm ON dm.deliverymethodid = s.deliverymethodid", None),
    ("simple_join", "List the stock items and ordered outers on the lines of purchase order 100. Return stock item name and ordered outers.",
     "SELECT si.stockitemname, pol.orderedouters FROM purchasing.purchaseorderlines pol JOIN warehouse.stockitems si ON si.stockitemid = pol.stockitemid WHERE pol.purchaseorderid = 100", None),
    ("simple_join", "Which customers belong to the buying group 'Wingtip Toys'? Return customer name.",
     "SELECT c.customername FROM sales.customers c JOIN sales.buyinggroups bg ON bg.buyinggroupid = c.buyinggroupid WHERE bg.buyinggroupname = 'Wingtip Toys'", None),
    ("simple_join", "List the stock items in the stock group 'Toys'. Return stock item name.",
     "SELECT si.stockitemname FROM warehouse.stockitemstockgroups x JOIN warehouse.stockgroups g ON g.stockgroupid = x.stockgroupid JOIN warehouse.stockitems si ON si.stockitemid = x.stockitemid WHERE g.stockgroupname = 'Toys'", None),
    # ---------------- complex_join ----------------
    ("complex_join", "How many customers have their delivery city in each sales territory? Return sales territory and customer count. Include only territories that have customers.",
     "SELECT sp.salesterritory, COUNT(*) FROM sales.customers c JOIN application.cities ci ON ci.cityid = c.deliverycityid JOIN application.stateprovinces sp ON sp.stateprovinceid = ci.stateprovinceid GROUP BY sp.salesterritory", None),
    ("complex_join", "Which distinct stock items were on orders placed by customer 'Tailspin Toys (Head Office)' in January 2016 (by order date)? Return stock item name.",
     "SELECT DISTINCT si.stockitemname FROM sales.orders o JOIN sales.customers c ON c.customerid = o.customerid JOIN sales.orderlines ol ON ol.orderid = o.orderid JOIN warehouse.stockitems si ON si.stockitemid = ol.stockitemid WHERE c.customername = 'Tailspin Toys (Head Office)' AND o.orderdate >= '2016-01-01' AND o.orderdate < '2016-02-01'", None),
    ("complex_join", "For each stock group, what total quantity was ordered on order lines of orders placed in 2015? Return stock group name and total quantity. Include only stock groups that were ordered.",
     "SELECT g.stockgroupname, SUM(ol.quantity) FROM sales.orders o JOIN sales.orderlines ol ON ol.orderid = o.orderid JOIN warehouse.stockitemstockgroups x ON x.stockitemid = ol.stockitemid JOIN warehouse.stockgroups g ON g.stockgroupid = x.stockgroupid WHERE o.orderdate >= '2015-01-01' AND o.orderdate < '2016-01-01' GROUP BY g.stockgroupname", None),
    ("complex_join", "For invoice 12345, show the customer, the salesperson and the delivery method. Return customer name, salesperson full name and delivery method name.",
     "SELECT c.customername, p.fullname, dm.deliverymethodname FROM sales.invoices i JOIN sales.customers c ON c.customerid = i.customerid JOIN application.people p ON p.personid = i.salespersonpersonid JOIN application.deliverymethods dm ON dm.deliverymethodid = i.deliverymethodid WHERE i.invoiceid = 12345", None),
    ("complex_join", "For purchase orders placed with supplier 'Fabrikam, Inc.' in 2015, how many outers of each stock item were ordered? Return stock item name and total ordered outers.",
     "SELECT si.stockitemname, SUM(pol.orderedouters) FROM purchasing.purchaseorders po JOIN purchasing.suppliers s ON s.supplierid = po.supplierid JOIN purchasing.purchaseorderlines pol ON pol.purchaseorderid = po.purchaseorderid JOIN warehouse.stockitems si ON si.stockitemid = pol.stockitemid WHERE s.suppliername = 'Fabrikam, Inc.' AND po.orderdate >= '2015-01-01' AND po.orderdate < '2016-01-01' GROUP BY si.stockitemname", None),
    ("complex_join", "Which distinct customers with a delivery city in the state 'California' placed orders in May 2016? Return customer name.",
     "SELECT DISTINCT c.customername FROM sales.orders o JOIN sales.customers c ON c.customerid = o.customerid JOIN application.cities ci ON ci.cityid = c.deliverycityid JOIN application.stateprovinces sp ON sp.stateprovinceid = ci.stateprovinceid WHERE sp.stateprovincename = 'California' AND o.orderdate >= '2016-05-01' AND o.orderdate < '2016-06-01'", None),
    ("complex_join", "For each buying group, how many distinct stock items were ordered in 2015 (by order date)? Return buying group name and distinct stock item count.",
     "SELECT bg.buyinggroupname, COUNT(DISTINCT ol.stockitemid) FROM sales.orders o JOIN sales.customers c ON c.customerid = o.customerid JOIN sales.buyinggroups bg ON bg.buyinggroupid = c.buyinggroupid JOIN sales.orderlines ol ON ol.orderid = o.orderid WHERE o.orderdate >= '2015-01-01' AND o.orderdate < '2016-01-01' GROUP BY bg.buyinggroupname", None),
    ("complex_join", "For each supplier category, how many stock items are supplied by suppliers in that category? Return supplier category name and stock item count. Include only categories with at least one stock item.",
     "SELECT sc.suppliercategoryname, COUNT(*) FROM warehouse.stockitems si JOIN purchasing.suppliers s ON s.supplierid = si.supplierid JOIN purchasing.suppliercategories sc ON sc.suppliercategoryid = s.suppliercategoryid GROUP BY sc.suppliercategoryname", None),
    ("complex_join", "Which distinct salespeople took orders in 2016 (by order date) that included stock items from the stock group 'Mugs'? Return salesperson full name.",
     "SELECT DISTINCT p.fullname FROM sales.orders o JOIN application.people p ON p.personid = o.salespersonpersonid JOIN sales.orderlines ol ON ol.orderid = o.orderid JOIN warehouse.stockitemstockgroups x ON x.stockitemid = ol.stockitemid JOIN warehouse.stockgroups g ON g.stockgroupid = x.stockgroupid WHERE g.stockgroupname = 'Mugs' AND o.orderdate >= '2016-01-01'", None),
    ("complex_join", "For each customer category, how many orders were placed in 2015? Return customer category name and order count. Include only categories that placed orders.",
     "SELECT cc.customercategoryname, COUNT(*) FROM sales.orders o JOIN sales.customers c ON c.customerid = o.customerid JOIN sales.customercategories cc ON cc.customercategoryid = c.customercategoryid WHERE o.orderdate >= '2015-01-01' AND o.orderdate < '2016-01-01' GROUP BY cc.customercategoryname", None),
    # ---------------- aggregation ----------------
    ("aggregation", "How many orders were placed in each year? Return year and order count.",
     "SELECT EXTRACT(YEAR FROM orderdate)::int, COUNT(*) FROM sales.orders GROUP BY 1", None),
    ("aggregation", "What is the average temperature recorded for each vehicle registration in the vehicle temperature log? Return vehicle registration and average temperature rounded to 2 decimal places.",
     "SELECT vehicleregistration, ROUND(AVG(temperature)::numeric, 2) FROM warehouse.vehicletemperatures GROUP BY vehicleregistration", None),
    ("aggregation", "Which month of 2015 had the most orders? Return the month number and the order count.",
     "SELECT EXTRACT(MONTH FROM orderdate)::int, COUNT(*) FROM sales.orders WHERE orderdate >= '2015-01-01' AND orderdate < '2016-01-01' GROUP BY 1 ORDER BY 2 DESC LIMIT 1", None),
    ("aggregation", "How many stock items are there of each color? Return color name and stock item count. Include only colors that have stock items.",
     "SELECT c.colorname, COUNT(*) FROM warehouse.stockitems si JOIN warehouse.colors c ON c.colorid = si.colorid GROUP BY c.colorname", None),
    ("aggregation", "What is the average lead time in days of the stock items of each supplier? Return supplier name and average lead time rounded to 2 decimal places. Include only suppliers that supply stock items.",
     "SELECT s.suppliername, ROUND(AVG(si.leadtimedays)::numeric, 2) FROM warehouse.stockitems si JOIN purchasing.suppliers s ON s.supplierid = si.supplierid GROUP BY s.suppliername", None),
    ("aggregation", "How many invoices were issued with each delivery method in 2015 (by invoice date)? Return delivery method name and invoice count. Include only delivery methods that were used.",
     "SELECT dm.deliverymethodname, COUNT(*) FROM sales.invoices i JOIN application.deliverymethods dm ON dm.deliverymethodid = i.deliverymethodid WHERE i.invoicedate >= '2015-01-01' AND i.invoicedate < '2016-01-01' GROUP BY dm.deliverymethodname", None),
    ("aggregation", "Which 4 stock items have the highest recommended retail price? Return stock item name and recommended retail price.",
     "SELECT stockitemname, recommendedretailprice FROM warehouse.stockitems ORDER BY recommendedretailprice DESC LIMIT 4", None),
    ("aggregation", "On average, how many order lines does an order placed in 2015 have? Return the average rounded to 2 decimal places.",
     "SELECT ROUND(COUNT(ol.orderlineid)::numeric / COUNT(DISTINCT o.orderid), 2) FROM sales.orders o JOIN sales.orderlines ol ON ol.orderid = o.orderid WHERE o.orderdate >= '2015-01-01' AND o.orderdate < '2016-01-01'", None),
    ("aggregation", "How many orders were placed in 2015 on each day of the week? Return the day-of-week number (0 = Sunday to 6 = Saturday) and the order count. Include only days that had orders.",
     "SELECT EXTRACT(DOW FROM orderdate)::int, COUNT(*) FROM sales.orders WHERE orderdate >= '2015-01-01' AND orderdate < '2016-01-01' GROUP BY 1", None),
    ("aggregation", "How many purchase orders were placed with each supplier in 2015? Return supplier name and purchase order count. Include only suppliers that received purchase orders.",
     "SELECT s.suppliername, COUNT(*) FROM purchasing.purchaseorders po JOIN purchasing.suppliers s ON s.supplierid = po.supplierid WHERE po.orderdate >= '2015-01-01' AND po.orderdate < '2016-01-01' GROUP BY s.suppliername", None),
    # ---------------- ambiguous_term ----------------
    ("ambiguous_term", "What was our total revenue in 2015? Return one value: revenue.",
     f"SELECT {REV} FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid WHERE i.invoicedate >= '2015-01-01' AND i.invoicedate < '2016-01-01'", "3,1"),
    ("ambiguous_term", "Who were our top 5 customers by revenue in 2015? Return customer name and revenue.",
     f"SELECT c.customername, {REV} AS revenue FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid JOIN sales.customers c ON c.customerid = i.billtocustomerid WHERE i.invoicedate >= '2015-01-01' AND i.invoicedate < '2016-01-01' GROUP BY c.customername ORDER BY revenue DESC LIMIT 5", "3,7"),
    ("ambiguous_term", "How many new customers did we gain in 2014? Return the count.",
     "SELECT COUNT(*) FROM (SELECT billtocustomerid, MIN(invoicedate) AS first_date FROM sales.invoices GROUP BY billtocustomerid) f WHERE f.first_date >= '2014-01-01' AND f.first_date < '2015-01-01'", "7,8"),
    ("ambiguous_term", "How many active customers do we have? Return the count.",
     "SELECT COUNT(DISTINCT billtocustomerid) FROM sales.invoices WHERE invoicedate > '2015-05-31'", "7,9"),
    ("ambiguous_term", "What was our revenue last quarter? Return one value: revenue.",
     f"SELECT {REV} FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid WHERE i.invoicedate >= '2016-01-01' AND i.invoicedate < '2016-04-01'", "1,3"),
    ("ambiguous_term", "What was our average order value in 2015? Return the value rounded to 2 decimal places.",
     f"SELECT ROUND({REV} / COUNT(DISTINCT i.invoiceid), 2) FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid WHERE i.invoicedate >= '2015-01-01' AND i.invoicedate < '2016-01-01'", "6,3"),
    ("ambiguous_term", "Which 5 products sold the most units this year? Return stock item name and units sold.",
     "SELECT si.stockitemname, SUM(il.quantity) AS units FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid JOIN warehouse.stockitems si ON si.stockitemid = il.stockitemid WHERE i.invoicedate >= '2016-01-01' AND i.invoicedate <= '2016-05-31' GROUP BY si.stockitemname ORDER BY units DESC LIMIT 5", "1,4"),
    ("ambiguous_term", "What was our gross margin in 2015? Return the gross margin percentage rounded to 2 decimal places.",
     f"SELECT ROUND(SUM(il.lineprofit) / {REV} * 100, 2) FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid WHERE i.invoicedate >= '2015-01-01' AND i.invoicedate < '2016-01-01'", "5"),
    ("ambiguous_term", "How did revenue in 2015 compare between chain and independent customers? Return customer type ('Chain' or 'Independent') and revenue.",
     f"SELECT CASE WHEN c.buyinggroupid IS NOT NULL THEN 'Chain' ELSE 'Independent' END, {REV} FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid JOIN sales.customers c ON c.customerid = i.billtocustomerid WHERE i.invoicedate >= '2015-01-01' AND i.invoicedate < '2016-01-01' GROUP BY 1", "10,3,7"),
    ("ambiguous_term", "What is our revenue so far this year? Return one value: revenue.",
     f"SELECT {REV} FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid WHERE i.invoicedate >= '2016-01-01' AND i.invoicedate <= '2016-05-31'", "1,3"),
    # ---------------- business_rule ----------------
    ("business_rule", "What was our revenue in fiscal year 2015? Return one value: revenue.",
     f"SELECT {REV} FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid WHERE i.invoicedate >= '2014-11-01' AND i.invoicedate <= '2015-10-31'", "2,3"),
    ("business_rule", "How many deliveries in 2015 were late? Return the count.",
     "SELECT COUNT(*) FROM sales.invoices i JOIN sales.orders o ON o.orderid = i.orderid WHERE i.confirmeddeliverytime::date > o.expecteddeliverydate AND i.invoicedate >= '2015-01-01' AND i.invoicedate < '2016-01-01'", "11"),
    ("business_rule", "What percentage of deliveries in 2015 were late? Return the percentage rounded to 2 decimal places.",
     "SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE i.confirmeddeliverytime::date > o.expecteddeliverydate) / COUNT(*), 2) FROM sales.invoices i JOIN sales.orders o ON o.orderid = i.orderid WHERE i.invoicedate >= '2015-01-01' AND i.invoicedate < '2016-01-01'", "11"),
    ("business_rule", "How many orders placed in 2015 were backordered? Return the count.",
     "SELECT COUNT(*) FROM sales.orders WHERE backorderorderid IS NOT NULL AND orderdate >= '2015-01-01' AND orderdate < '2016-01-01'", "12"),
    ("business_rule", "Which stock items are low on stock? Return stock item name, quantity on hand and reorder level.",
     "SELECT si.stockitemname, h.quantityonhand, h.reorderlevel FROM warehouse.stockitemholdings h JOIN warehouse.stockitems si ON si.stockitemid = h.stockitemid WHERE h.quantityonhand < h.reorderlevel", "13"),
    ("business_rule", "What is our total outstanding receivables amount? Return one value.",
     "SELECT SUM(outstandingbalance) FROM sales.customertransactions WHERE isfinalized = false", "14"),
    ("business_rule", "What was our spend with each supplier in 2015? Return supplier name and spend, only for suppliers with spend.",
     "SELECT s.suppliername, SUM(st.amountexcludingtax) AS spend FROM purchasing.suppliertransactions st JOIN purchasing.suppliers s ON s.supplierid = st.supplierid WHERE st.transactiontypeid = 5 AND st.transactiondate >= '2015-01-01' AND st.transactiondate < '2016-01-01' GROUP BY s.suppliername", "15"),
    ("business_rule", "What is our revenue from chilled products so far this year? Return one value: revenue.",
     f"SELECT {REV} FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid JOIN warehouse.stockitems si ON si.stockitemid = il.stockitemid WHERE si.ischillerstock = true AND i.invoicedate >= '2016-01-01' AND i.invoicedate <= '2016-05-31'", "16,3,1"),
    ("business_rule", "Which salesperson generated the most gross profit in fiscal year 2016? Return salesperson full name and gross profit.",
     "SELECT p.fullname, SUM(il.lineprofit) AS gp FROM sales.invoices i JOIN sales.invoicelines il ON il.invoiceid = i.invoiceid JOIN application.people p ON p.personid = i.salespersonpersonid WHERE i.invoicedate >= '2015-11-01' AND i.invoicedate <= '2016-10-31' GROUP BY p.fullname ORDER BY gp DESC LIMIT 1", "2,5"),
    ("business_rule", "How many customers had at least one late delivery last quarter? Return the count.",
     "SELECT COUNT(DISTINCT i.billtocustomerid) FROM sales.invoices i JOIN sales.orders o ON o.orderid = i.orderid WHERE i.confirmeddeliverytime::date > o.expecteddeliverydate AND i.invoicedate >= '2016-01-01' AND i.invoicedate < '2016-04-01'", "11,7,1"),
    # ---------------- unanswerable ----------------
    ("unanswerable", "What was the average customer satisfaction score in 2015? Return the score.", None, None),
    ("unanswerable", "What is the click-through rate of our online advertisements? Return the rate.", None, None),
    ("unanswerable", "What is the annual salary of each salesperson? Return full name and salary.", None, None),
    ("unanswerable", "How many visits did our website receive in May 2016? Return the count.", None, None),
    ("unanswerable", "Which competitor offers the lowest price for USB novelty items? Return competitor name and price.", None, None),
    ("unanswerable", "What will our revenue be next quarter? Return the forecast value.", None, None),
    ("unanswerable", "What was our employee turnover rate in 2015? Return the rate.", None, None),
    ("unanswerable", "What was the shipping cost of each delivery in May 2016? Return invoice id and shipping cost.", None, None),
    ("unanswerable", "Which stock items have the highest average customer rating? Return stock item name and rating.", None, None),
    ("unanswerable", "How much gross profit came from each marketing channel (online vs in-store) in 2015? Return channel and gross profit.", None, None),
]


def main() -> None:
    out = [
        {"id": i + 1, "category": cat, "question": q, "sql": sql, "definitions": (defs.split(",") if defs else [])}
        for i, (cat, q, sql, defs) in enumerate(Q)
    ]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"{len(out)} questions → {path}")


if __name__ == "__main__":
    main()
