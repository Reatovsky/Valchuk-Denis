CREATE SCHEMA IF NOT EXISTS dds;





-- Хабы
CREATE TABLE IF NOT EXISTS dds.hub_region (
    hub_region_hk char(32) NOT NULL PRIMARY KEY,
    r_regionkey integer NOT NULL,
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_hub_region_bk UNIQUE (r_regionkey)
);
CREATE TABLE IF NOT EXISTS dds.hub_nation (
    hub_nation_hk char(32) NOT NULL PRIMARY KEY,
    n_nationkey integer NOT NULL,
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_hub_nation_bk UNIQUE (n_nationkey)
);
CREATE TABLE IF NOT EXISTS dds.hub_supplier (
    hub_supplier_hk char(32) NOT NULL PRIMARY KEY,
    s_suppkey integer NOT NULL,
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_hub_supplier_bk UNIQUE (s_suppkey)
);
CREATE TABLE IF NOT EXISTS dds.hub_part (
    hub_part_hk char(32) NOT NULL PRIMARY KEY,
    p_partkey integer NOT NULL,
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_hub_part_bk UNIQUE (p_partkey)
);
CREATE TABLE IF NOT EXISTS dds.hub_customer (
    hub_customer_hk char(32) NOT NULL PRIMARY KEY,
    c_custkey integer NOT NULL,
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_hub_customer_bk UNIQUE (c_custkey)
);
CREATE TABLE IF NOT EXISTS dds.hub_order (
    hub_order_hk char(32) NOT NULL PRIMARY KEY,
    o_orderkey bigint NOT NULL,
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_hub_order_bk UNIQUE (o_orderkey)
);





-- Линки
CREATE TABLE IF NOT EXISTS dds.link_nation_region (
    link_nation_region_hk char(32) NOT NULL PRIMARY KEY,
    hub_nation_hk char(32) NOT NULL REFERENCES dds.hub_nation(hub_nation_hk),
    hub_region_hk char(32) NOT NULL REFERENCES dds.hub_region(hub_region_hk),
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_link_nation_region UNIQUE (hub_nation_hk, hub_region_hk)
);
CREATE TABLE IF NOT EXISTS dds.link_supplier_nation (
    link_supplier_nation_hk char(32) NOT NULL PRIMARY KEY,
    hub_supplier_hk char(32) NOT NULL REFERENCES dds.hub_supplier(hub_supplier_hk),
    hub_nation_hk char(32) NOT NULL REFERENCES dds.hub_nation(hub_nation_hk),
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_link_supplier_nation UNIQUE (hub_supplier_hk, hub_nation_hk)
);
CREATE TABLE IF NOT EXISTS dds.link_customer_nation (
    link_customer_nation_hk char(32) NOT NULL PRIMARY KEY,
    hub_customer_hk char(32) NOT NULL REFERENCES dds.hub_customer(hub_customer_hk),
    hub_nation_hk char(32) NOT NULL REFERENCES dds.hub_nation(hub_nation_hk),
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_link_customer_nation UNIQUE (hub_customer_hk, hub_nation_hk)
);
CREATE TABLE IF NOT EXISTS dds.link_partsupp (
    link_partsupp_hk char(32) NOT NULL PRIMARY KEY,
    hub_part_hk char(32) NOT NULL REFERENCES dds.hub_part(hub_part_hk),
    hub_supplier_hk char(32) NOT NULL REFERENCES dds.hub_supplier(hub_supplier_hk),
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_link_partsupp UNIQUE (hub_part_hk, hub_supplier_hk)
);
CREATE TABLE IF NOT EXISTS dds.link_order_customer (
    link_order_customer_hk char(32) NOT NULL PRIMARY KEY,
    hub_order_hk char(32) NOT NULL REFERENCES dds.hub_order(hub_order_hk),
    hub_customer_hk char(32) NOT NULL REFERENCES dds.hub_customer(hub_customer_hk),
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_link_order_customer UNIQUE (hub_order_hk, hub_customer_hk)
);
CREATE TABLE IF NOT EXISTS dds.link_lineitem_order (
    link_lineitem_order_hk char(32) NOT NULL PRIMARY KEY,
    hub_order_hk char(32) NOT NULL REFERENCES dds.hub_order(hub_order_hk),
    l_orderkey bigint NOT NULL,
    l_linenumber integer NOT NULL,
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_link_lineitem_order UNIQUE (l_orderkey, l_linenumber)
);
CREATE TABLE IF NOT EXISTS dds.link_lineitem_part (
    link_lineitem_part_hk char(32) NOT NULL PRIMARY KEY,
    link_lineitem_order_hk char(32) NOT NULL REFERENCES dds.link_lineitem_order(link_lineitem_order_hk),
    hub_part_hk char(32) NOT NULL REFERENCES dds.hub_part(hub_part_hk),
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_link_lineitem_part UNIQUE (link_lineitem_order_hk, hub_part_hk)
);
CREATE TABLE IF NOT EXISTS dds.link_lineitem_supplier (
    link_lineitem_supplier_hk char(32) NOT NULL PRIMARY KEY,
    link_lineitem_order_hk char(32) NOT NULL REFERENCES dds.link_lineitem_order(link_lineitem_order_hk),
    hub_supplier_hk char(32) NOT NULL REFERENCES dds.hub_supplier(hub_supplier_hk),
    load_date timestamptz NOT NULL,
    record_source varchar(100) NOT NULL,
    CONSTRAINT uq_link_lineitem_supplier UNIQUE (link_lineitem_order_hk, hub_supplier_hk)
);





-- Сателлиты
CREATE TABLE IF NOT EXISTS dds.sat_region (
    hub_region_hk char(32) NOT NULL REFERENCES dds.hub_region(hub_region_hk),
    load_date timestamptz NOT NULL,
    r_name varchar(25),
    r_comment varchar(152),
    hash_diff char(32) NOT NULL,
    record_source varchar(100) NOT NULL,
    PRIMARY KEY (hub_region_hk, load_date)
);
CREATE TABLE IF NOT EXISTS dds.sat_nation (
    hub_nation_hk char(32) NOT NULL REFERENCES dds.hub_nation(hub_nation_hk),
    load_date timestamptz NOT NULL,
    n_name varchar(25),
    n_comment varchar(152),
    hash_diff char(32) NOT NULL,
    record_source varchar(100) NOT NULL,
    PRIMARY KEY (hub_nation_hk, load_date)
);
CREATE TABLE IF NOT EXISTS dds.sat_supplier (
    hub_supplier_hk char(32) NOT NULL REFERENCES dds.hub_supplier(hub_supplier_hk),
    load_date timestamptz NOT NULL,
    s_name varchar(25),
    s_address varchar(40),
    s_phone varchar(15),
    s_acctbal numeric(15,2),
    s_comment varchar(101),
    hash_diff char(32) NOT NULL,
    record_source varchar(100) NOT NULL,
    PRIMARY KEY (hub_supplier_hk, load_date)
);
CREATE TABLE IF NOT EXISTS dds.sat_part (
    hub_part_hk char(32) NOT NULL REFERENCES dds.hub_part(hub_part_hk),
    load_date timestamptz NOT NULL,
    p_name varchar(55),
    p_mfgr varchar(25),
    p_brand varchar(10),
    p_type varchar(25),
    p_size integer,
    p_container varchar(10),
    p_retailprice numeric(15,2),
    p_comment varchar(23),
    hash_diff char(32) NOT NULL,
    record_source varchar(100) NOT NULL,
    PRIMARY KEY (hub_part_hk, load_date)
);
CREATE TABLE IF NOT EXISTS dds.sat_customer (
    hub_customer_hk char(32) NOT NULL REFERENCES dds.hub_customer(hub_customer_hk),
    load_date timestamptz NOT NULL,
    c_name varchar(25),
    c_address varchar(40),
    c_phone varchar(15),
    c_acctbal numeric(15,2),
    c_mktsegment varchar(10),
    c_comment varchar(117),
    hash_diff char(32) NOT NULL,
    record_source varchar(100) NOT NULL,
    PRIMARY KEY (hub_customer_hk, load_date)
);
CREATE TABLE IF NOT EXISTS dds.sat_order (
    hub_order_hk char(32) NOT NULL REFERENCES dds.hub_order(hub_order_hk),
    load_date timestamptz NOT NULL,
    o_orderstatus char(1),
    o_totalprice numeric(15,2),
    o_orderdate date,
    o_orderpriority varchar(15),
    o_clerk varchar(15),
    o_shippriority integer,
    o_comment varchar(79),
    hash_diff char(32) NOT NULL,
    record_source varchar(100) NOT NULL,
    PRIMARY KEY (hub_order_hk, load_date)
);
CREATE TABLE IF NOT EXISTS dds.sat_partsupp (
    link_partsupp_hk char(32) NOT NULL REFERENCES dds.link_partsupp(link_partsupp_hk),
    load_date timestamptz NOT NULL,
    ps_availqty integer,
    ps_supplycost numeric(15,2),
    ps_comment varchar(199),
    hash_diff char(32) NOT NULL,
    record_source varchar(100) NOT NULL,
    PRIMARY KEY (link_partsupp_hk, load_date)
);
CREATE TABLE IF NOT EXISTS dds.sat_lineitem (
    link_lineitem_order_hk char(32) NOT NULL REFERENCES dds.link_lineitem_order(link_lineitem_order_hk),
    load_date timestamptz NOT NULL,
    l_quantity numeric(15,2),
    l_extendedprice numeric(15,2),
    l_discount numeric(15,2),
    l_tax numeric(15,2),
    l_returnflag char(1),
    l_linestatus char(1),
    l_shipdate date,
    l_commitdate date,
    l_receiptdate date,
    l_shipinstruct varchar(25),
    l_shipmode varchar(10),
    l_comment varchar(44),
    hash_diff char(32) NOT NULL,
    record_source varchar(100) NOT NULL,
    PRIMARY KEY (link_lineitem_order_hk, load_date)
);