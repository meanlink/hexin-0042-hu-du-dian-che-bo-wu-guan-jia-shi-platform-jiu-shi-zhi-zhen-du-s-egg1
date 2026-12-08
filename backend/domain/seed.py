def seed(conn):
    conn.execute(
        "INSERT INTO dial_instruments(accession,label,top_rpm,sweep_deg,allowed_hysteresis_deg) "
        "VALUES ('TRAM-17-ARC','河湾有轨车展台回转示教表',100,175,6) ON CONFLICT (accession) DO NOTHING"
    )
