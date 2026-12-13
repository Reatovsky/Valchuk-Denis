import psycopg2
import trino
import hashlib
import argparse
import sys
import datetime as dt

trino_conn = trino.dbapi.connect(host='localhost', port=8080, user='guest', catalog='tpch', schema='tiny')
pg_conn = psycopg2.connect(host='localhost', port=5432, dbname='postgres', user='postgres', password='postgres')
pg_conn.autocommit = False
source = 'tpch.tiny'


def md5(*parts) -> str:
    s = '|'.join('' if p is None else str(p) for p in parts)
    return hashlib.md5(s.encode('utf-8')).hexdigest()


def trino_fetch(sql: str):
    cur = trino_conn.cursor()
    cur.execute(sql)
    cols = [d[0].lower() for d in cur.description]
    rows = cur.fetchall()
    return cols, rows


def pg_executemany(sql: str, rows: list):
    with pg_conn.cursor() as cur:
        cur.executemany(sql, rows)
    pg_conn.commit()


def load_hub_region(load_ts):
    _, rows = trino_fetch('select regionkey from tpch.tiny.region')

    data = [(md5(r[0]), r[0], load_ts, f'{source}.region') for r in rows]
    pg_executemany('insert into dds.hub_region (hub_region_hk, r_regionkey, load_date, record_source) values (%s,%s,%s,%s) on conflict (hub_region_hk) do nothing', data)


def load_hub_nation(load_ts):
    _, rows = trino_fetch('select nationkey from tpch.tiny.nation')

    data = [(md5(r[0]), r[0], load_ts, f'{source}.nation') for r in rows]
    pg_executemany('insert into dds.hub_nation (hub_nation_hk, n_nationkey, load_date, record_source) values (%s,%s,%s,%s) on conflict (hub_nation_hk) do nothing', data)


def load_hub_supplier(load_ts):
    _, rows = trino_fetch('select suppkey from tpch.tiny.supplier')

    data = [(md5(r[0]), r[0], load_ts, f'{source}.supplier') for r in rows]
    pg_executemany('insert into dds.hub_supplier (hub_supplier_hk, s_suppkey, load_date, record_source) values (%s,%s,%s,%s) on conflict (hub_supplier_hk) do nothing', data)


def load_hub_part(load_ts):
    _, rows = trino_fetch('select partkey from tpch.tiny.part')

    data = [(md5(r[0]), r[0], load_ts, f'{source}.part') for r in rows]
    pg_executemany('insert into dds.hub_part (hub_part_hk, p_partkey, load_date, record_source) values (%s,%s,%s,%s) on conflict (hub_part_hk) do nothing', data)


def load_hub_customer(load_ts):
    _, rows = trino_fetch('select custkey from tpch.tiny.customer')

    data = [(md5(r[0]), r[0], load_ts, f'{source}.customer') for r in rows]
    pg_executemany('insert into dds.hub_customer (hub_customer_hk, c_custkey, load_date, record_source) values (%s,%s,%s,%s) on conflict (hub_customer_hk) do nothing', data)


def load_hub_order(load_ts, date_filter=None):
    if date_filter:
        sql = f"select orderkey from tpch.tiny.orders where orderdate = DATE '{date_filter}'"
    else:
        sql = 'select orderkey from tpch.tiny.orders'

    _, rows = trino_fetch(sql)

    data = [(md5(r[0]), r[0], load_ts, f'{source}.orders') for r in rows]
    pg_executemany('insert into dds.hub_order (hub_order_hk, o_orderkey, load_date, record_source) values (%s,%s,%s,%s) on conflict (hub_order_hk) do nothing', data)


def load_link_nation_region(load_ts):
    _, rows = trino_fetch('select nationkey, regionkey from tpch.tiny.nation')

    data = [(md5(r[0], r[1]), md5(r[0]), md5(r[1]), load_ts, f'{source}.nation') for r in rows]
    pg_executemany('insert into dds.link_nation_region (link_nation_region_hk, hub_nation_hk, hub_region_hk, load_date, record_source) values (%s,%s,%s,%s,%s) on conflict (link_nation_region_hk) do nothing', data)


def load_link_supplier_nation(load_ts):
    _, rows = trino_fetch('select suppkey, nationkey from tpch.tiny.supplier')

    data = [(md5(r[0], r[1]), md5(r[0]), md5(r[1]), load_ts, f'{source}.supplier') for r in rows]
    pg_executemany('insert into dds.link_supplier_nation (link_supplier_nation_hk, hub_supplier_hk, hub_nation_hk, load_date, record_source) values (%s,%s,%s,%s,%s) on conflict (link_supplier_nation_hk) do nothing', data)


def load_link_customer_nation(load_ts):
    _, rows = trino_fetch('select custkey, nationkey from tpch.tiny.customer')

    data = [(md5(r[0], r[1]), md5(r[0]), md5(r[1]), load_ts, f'{source}.customer') for r in rows]
    pg_executemany('insert into dds.link_customer_nation (link_customer_nation_hk, hub_customer_hk, hub_nation_hk, load_date, record_source) values (%s,%s,%s,%s,%s) on conflict (link_customer_nation_hk) do nothing', data)


def load_link_partsupp(load_ts):
    _, rows = trino_fetch('select partkey, suppkey from tpch.tiny.partsupp')

    data = [(md5(r[0], r[1]), md5(r[0]), md5(r[1]), load_ts, f'{source}.partsupp') for r in rows]
    pg_executemany('insert into dds.link_partsupp (link_partsupp_hk, hub_part_hk, hub_supplier_hk, load_date, record_source) values (%s,%s,%s,%s,%s) on conflict (link_partsupp_hk) do nothing', data)


def load_link_order_customer(load_ts, date_filter=None):
    where = f"where orderdate = DATE '{date_filter}'" if date_filter else ''
    _, rows = trino_fetch(f'select orderkey, custkey from tpch.tiny.orders {where}')

    data = [(md5(r[0], r[1]), md5(r[0]), md5(r[1]), load_ts, f'{source}.orders') for r in rows]
    pg_executemany('insert into dds.link_order_customer (link_order_customer_hk, hub_order_hk, hub_customer_hk, load_date, record_source) values (%s,%s,%s,%s,%s) on conflict (link_order_customer_hk) do nothing', data)


def load_link_lineitem(load_ts, date_filter=None):
    join = 'JOIN tpch.tiny.orders o ON l.orderkey = o.orderkey' if date_filter else ''
    where = f"where o.orderdate = DATE '{date_filter}'" if date_filter else ''
    sql = f'select l.orderkey, l.linenumber, l.partkey, l.suppkey from tpch.tiny.lineitem l {join} {where}'
    _, rows = trino_fetch(sql)

    data = [(md5(r[0], r[1]), md5(r[0]), r[0], r[1], load_ts, f'{source}.lineitem') for r in rows]
    pg_executemany('insert into dds.link_lineitem_order (link_lineitem_order_hk, hub_order_hk, l_orderkey, l_linenumber, load_date, record_source) values (%s,%s,%s,%s,%s,%s) on conflict (link_lineitem_order_hk) do nothing', data)

    data = [(md5(r[0], r[1], r[2]), md5(r[0], r[1]), md5(r[2]), load_ts, f'{source}.lineitem') for r in rows]
    pg_executemany('insert into dds.link_lineitem_part (link_lineitem_part_hk, link_lineitem_order_hk, hub_part_hk, load_date, record_source) values (%s,%s,%s,%s,%s) on conflict (link_lineitem_part_hk) do nothing', data)

    data = [(md5(r[0], r[1], r[3]), md5(r[0], r[1]), md5(r[3]), load_ts, f'{source}.lineitem') for r in rows]
    pg_executemany('insert into dds.link_lineitem_supplier (link_lineitem_supplier_hk, link_lineitem_order_hk, hub_supplier_hk, load_date, record_source) values (%s,%s,%s,%s,%s) on conflict (link_lineitem_supplier_hk) do nothing', data)


def load_sat_region(load_ts):
    _, rows = trino_fetch('select regionkey, name, comment from tpch.tiny.region')

    data = [(md5(r[0]), load_ts, r[1], r[2], md5(r[1], r[2]), f'{source}.region') for r in rows]
    pg_executemany('insert into dds.sat_region (hub_region_hk, load_date, r_name, r_comment, hash_diff, record_source) values (%s,%s,%s,%s,%s,%s) on conflict (hub_region_hk, load_date) do nothing', data)


def load_sat_nation(load_ts):
    _, rows = trino_fetch('select nationkey, name, comment from tpch.tiny.nation')

    data = [(md5(r[0]), load_ts, r[1], r[2], md5(r[1], r[2]), f'{source}.nation') for r in rows]
    pg_executemany('insert into dds.sat_nation (hub_nation_hk, load_date, n_name, n_comment, hash_diff, record_source) values (%s,%s,%s,%s,%s,%s) on conflict (hub_nation_hk, load_date) do nothing', data)


def load_sat_supplier(load_ts):
    _, rows = trino_fetch('select suppkey, name, address, phone, acctbal, comment from tpch.tiny.supplier')

    data = [(md5(r[0]), load_ts, r[1], r[2], r[3], r[4], r[5], md5(r[1], r[2], r[3], r[4], r[5]), f'{source}.supplier') for r in rows]
    pg_executemany('insert into dds.sat_supplier (hub_supplier_hk, load_date, s_name, s_address, s_phone, s_acctbal, s_comment, hash_diff, record_source) values (%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict (hub_supplier_hk, load_date) do nothing', data)


def load_sat_part(load_ts):
    _, rows = trino_fetch('select partkey, name, mfgr, brand, type, size, container, retailprice, comment from tpch.tiny.part')

    data = [(md5(r[0]), load_ts, r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], md5(r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8]), f'{source}.part') for r in rows]
    pg_executemany('insert into dds.sat_part (hub_part_hk, load_date, p_name, p_mfgr, p_brand, p_type, p_size, p_container, p_retailprice, p_comment, hash_diff, record_source) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict (hub_part_hk, load_date) do nothing', data)


def load_sat_customer(load_ts):
    _, rows = trino_fetch('select custkey, name, address, phone, acctbal, mktsegment, comment from tpch.tiny.customer')

    data = [(md5(r[0]), load_ts, r[1], r[2], r[3], r[4], r[5], r[6], md5(r[1], r[2], r[3], r[4], r[5], r[6]), f'{source}.customer') for r in rows]
    pg_executemany('insert into dds.sat_customer (hub_customer_hk, load_date, c_name, c_address, c_phone, c_acctbal, c_mktsegment, c_comment, hash_diff, record_source) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict (hub_customer_hk, load_date) do nothing', data)


def load_sat_order(load_ts, date_filter=None):
    where = f"where orderdate = DATE '{date_filter}'" if date_filter else ''
    _, rows = trino_fetch(f'select orderkey, orderstatus, totalprice, orderdate, orderpriority, clerk, shippriority, comment from tpch.tiny.orders {where}')

    data = [(md5(r[0]), load_ts, r[1], r[2], r[3], r[4], r[5], r[6], r[7], md5(r[1], r[2], r[3], r[4], r[5], r[6], r[7]), f'{source}.orders') for r in rows]
    pg_executemany('insert into dds.sat_order (hub_order_hk, load_date, o_orderstatus, o_totalprice, o_orderdate, o_orderpriority, o_clerk, o_shippriority, o_comment, hash_diff, record_source) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict (hub_order_hk, load_date) do nothing', data)


def load_sat_partsupp(load_ts):
    _, rows = trino_fetch('select partkey, suppkey, availqty, supplycost, comment from tpch.tiny.partsupp')

    data = [(md5(r[0], r[1]), load_ts, r[2], r[3], r[4], md5(r[2], r[3], r[4]), f'{source}.partsupp') for r in rows]
    pg_executemany('insert into dds.sat_partsupp (link_partsupp_hk, load_date, ps_availqty, ps_supplycost, ps_comment, hash_diff, record_source) values (%s,%s,%s,%s,%s,%s,%s) on conflict (link_partsupp_hk, load_date) do nothing', data)


def load_sat_lineitem(load_ts, date_filter=None):
    join = 'JOIN tpch.tiny.orders o ON l.orderkey = o.orderkey' if date_filter else ''
    where = f"where o.orderdate = DATE '{date_filter}'" if date_filter else ''
    sql = f'''
        select l.orderkey, l.linenumber, l.quantity, l.extendedprice,
               l.discount, l.tax, l.returnflag, l.linestatus,
               l.shipdate, l.commitdate, l.receiptdate,
               l.shipinstruct, l.shipmode, l.comment
        from tpch.tiny.lineitem l
        {join}
        {where}
    '''
    _, rows = trino_fetch(sql)

    data = [(md5(r[0], r[1]), load_ts, r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12], r[13], md5(r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12], r[13]), f'{source}.lineitem') for r in rows]
    pg_executemany('insert into dds.sat_lineitem (link_lineitem_order_hk, load_date, l_quantity, l_extendedprice, l_discount, l_tax, l_returnflag, l_linestatus, l_shipdate, l_commitdate, l_receiptdate, l_shipinstruct, l_shipmode, l_comment, hash_diff, record_source) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict (link_lineitem_order_hk, load_date) do nothing', data)


def run_full(load_ts):
    load_hub_region(load_ts)
    load_hub_nation(load_ts)
    load_hub_supplier(load_ts)
    load_hub_part(load_ts)
    load_hub_customer(load_ts)
    load_hub_order(load_ts)

    load_link_nation_region(load_ts)
    load_link_supplier_nation(load_ts)
    load_link_customer_nation(load_ts)
    load_link_partsupp(load_ts)
    load_link_order_customer(load_ts)
    load_link_lineitem(load_ts)

    load_sat_region(load_ts)
    load_sat_nation(load_ts)
    load_sat_supplier(load_ts)
    load_sat_part(load_ts)
    load_sat_customer(load_ts)
    load_sat_order(load_ts)
    load_sat_partsupp(load_ts)
    load_sat_lineitem(load_ts)


def run_daily(load_ts, date_str):
    load_hub_region(load_ts)
    load_hub_nation(load_ts)
    load_hub_supplier(load_ts)
    load_hub_part(load_ts)
    load_hub_customer(load_ts)
    load_hub_order(load_ts, date_filter=date_str)

    load_link_nation_region(load_ts)
    load_link_supplier_nation(load_ts)
    load_link_customer_nation(load_ts)
    load_link_partsupp(load_ts)
    load_link_order_customer(load_ts, date_filter=date_str)
    load_link_lineitem(load_ts, date_filter=date_str)

    load_sat_region(load_ts)
    load_sat_nation(load_ts)
    load_sat_supplier(load_ts)
    load_sat_part(load_ts)
    load_sat_customer(load_ts)
    load_sat_order(load_ts, date_filter=date_str)
    load_sat_partsupp(load_ts)
    load_sat_lineitem(load_ts, date_filter=date_str)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--date', help='Дата заказа (YYYY-MM-DD) для инкремента')
    args = parser.parse_args()

    load_ts = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    if args.date:
        dt.date.fromisoformat(args.date)
        print(f'Инкрементальная загрузка за {args.date}, load_date={load_ts}')
        run_daily(load_ts, args.date)
    else:
        print(f'Полная загрузка tiny, load_date={load_ts}')
        run_full(load_ts)
    print('Готово.')


try:
    main()
except Exception as e:
    pg_conn.rollback()
    print(f'ОШИБКА: {e}', file=sys.stderr)
    sys.exit(1)