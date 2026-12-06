def near_atm_pcr(option_rows, spot, expiry):
    """option_rows: NFO instrument records enriched with live OI."""
    rows=[x for x in option_rows if str(x.get('expiry'))[:10]==str(expiry)[:10] and x.get('instrument_type') in ('CE','PE')]
    strikes=sorted({float(x['strike']) for x in rows})
    if not strikes: return None
    atm=min(range(len(strikes)),key=lambda i:abs(strikes[i]-spot))
    selected=set(strikes[max(0,atm-2):atm+3]); relevant=[x for x in rows if float(x['strike']) in selected]
    ce=sum(float(x.get('oi') or 0) for x in relevant if x['instrument_type']=='CE')
    pe=sum(float(x.get('oi') or 0) for x in relevant if x['instrument_type']=='PE')
    return {'atm':strikes[atm], 'pcr':pe/ce if ce else None, 'ce_oi':ce,'pe_oi':pe}
