"""Passively record a Pico sweep or timestamped records from an isolated DAQ.
No robot commands. Standard library only except --port, which needs pyserial.
"""
from pathlib import Path
import argparse, csv, json, time, sys, hashlib, math
from contextlib import nullcontext

def decode_soak(rows,reverse=False):
    seen=set();opens=[];bridges=[];uncertain=[]
    last=-1
    for t,i,j,y in rows:
        if t<=last or not (1<=i<=30 and 1<=j<=30 and 0<=y<=65535) or (i,j) in seen:
            raise ValueError('nonmonotone, duplicate or invalid ADC data')
        seen.add((i,j));last=t
        if 0.22<y/65535<.67:uncertain.append([i,j])
        elif ((31-i if reverse else i)==j and y/65535<=.22):opens.append(i)
        elif ((31-i if reverse else i)!=j and y/65535>=.67):bridges.append([i,j])
    if len(seen)!=900:raise ValueError("incomplete sweep")
    return dict(scan_us=last,potential_opens=opens,cross_paths=bridges,ambiguous=uncertain,
                screen_only=True,needs_review=bool(opens or bridges or uncertain))

def synthetic(fault=False):
    for i in range(30):
        for j in range(30):
            val=59100 if i==j else 40
            if fault and i==j==6:val=31
            if fault and (i,j) in [(3,4),(4,3)]:val=51000
            if fault and i==j==27:val=25000
            yield ((i*30+j+1)*500,i+1,j+1,val)

def stream(fd,kind):
    for line in fd:
        if isinstance(line,bytes):line=line.decode('ascii')
        line=line.strip()
        if line=='END':return
        if not line:continue
        parts=line.split(',')
        if kind=='scan':
            if len(parts)!=4:raise ValueError(line)
            yield tuple(map(int,parts))
        else:
            if len(parts)!=9:raise ValueError(line)
            row=tuple(map(float,parts))
            if not all(map(math.isfinite,row)):raise ValueError(line)
            yield row

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--out',type=Path)
    a.add_argument('--kind',choices=['scan','daq'],default='scan')
    a.add_argument('--port')
    a.add_argument('--scan-isolated-coupon',action='store_true',
                   help='Send SCAN once, only for an unpowered, isolated passive coupon')
    a.add_argument('--reverse',action='store_true')
    a.add_argument('--selftest',action='store_true')
    args=a.parse_args()
    if args.selftest:
        a=decode_soak(synthetic());b=decode_soak(synthetic(True))
        assert not a['needs_review'] and b['potential_opens']==[7] and b['cross_paths']==[[4,5],[5,4]] and b['ambiguous']==[[28,28]]
        for rows in [list(synthetic())[:-1],list(synthetic())+[(600000,1,1,5)]]:
            try:decode_soak(rows)
            except ValueError:pass
            else:raise AssertionError('missing failure')
        print(json.dumps(dict(origin='synthetic unit test; no device',clean=a,faults=b),indent=2))
        return
    if not args.out:raise SystemExit('--out must point to a new directory')
    if args.scan_isolated_coupon and not (args.port and args.kind=='scan'):
        raise SystemExit('--scan-isolated-coupon requires --port and --kind scan')
    args.out.mkdir(parents=True,exist_ok=False)
    if args.port:
        import serial
        src=serial.Serial(args.port,115200,timeout=30)
    else:src=nullcontext(sys.stdin)
    path=args.out/'raw.csv'
    header='device_us,tx,rx,adc16' if args.kind=='scan' else 'device_us,frame_id,x_mm,z_mm,f_ax_N,f_l_N,f_r_N,angle_deg,temp_C'
    rows=[]
    with path.open('x',newline='',encoding='utf8') as f,src as port:
        if args.scan_isolated_coupon:
            time.sleep(.5)
            port.reset_input_buffer()
            port.write(b'SCAN\n')
        w=csv.writer(f)
        w.writerow(['host_monotonic_ns']+header.split(','))
        for row in stream(port,args.kind):
            w.writerow((time.monotonic_ns(),*row));rows.append(row)
            if len(rows)%128==0:f.flush()
    if not rows:raise ValueError('no data')
    if any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):raise ValueError('check DAQ clock')
    outcome=decode_soak(rows,args.reverse) if args.kind=='scan' else dict(samples=len(rows))
    outcome.update(raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kind=args.kind,reverse=args.reverse)
    (args.out/'summary.json').write_text(json.dumps(outcome,indent=2))
    print(outcome)
if __name__=='__main__':main()
