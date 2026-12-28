"""MicroPython on RP2350. Test ONLY a disconnected, unpowered passive coupon.
No motion interface. Idle until operator types SCAN followed by newline.
"""
from machine import Pin, ADC
from time import sleep_us, ticks_us, ticks_diff
import sys

tx_sel = [Pin(i,Pin.OUT,value=0) for i in (0,1,2,3)]
rx_sel = [Pin(i,Pin.OUT,value=0) for i in (4,5,6,7)]
tx_en = [Pin(i,Pin.OUT,value=1) for i in (9,10)]
rx_en = [Pin(i,Pin.OUT,value=1) for i in (11,12)]
source = Pin(8,Pin.OUT,value=0)
adc = ADC(26)

def set_line(bank,pins,i):
    bank[0](1)
    bank[1](1)
    for b,pin in enumerate(pins):
        pin((i>>b)&1)
    bank[i//16](0)

def sweep():
    start=ticks_us()
    try:
        for i in range(30):
            source(0)
            set_line(tx_en, tx_sel, i)
            source(1)
            sleep_us(250)
            for j in range(30):
                set_line(rx_en, rx_sel, j)
                sleep_us(140)
                adc.read_u16()
                val=sum(adc.read_u16() for _ in range(8))//8
                print("%d,%d,%d,%d"%(ticks_diff(ticks_us(),start),i+1,j+1,val))
    finally:
        source(0)
        for p in tx_en+rx_en:
            p(1)
    print("END")

for line in sys.stdin:
    if line.strip()=="SCAN":
        sweep()
