#!/usr/bin/env python3
"""
EVE_PRIME Nano Infrastructure — Packet Core
Network ID: 23023 (from axiom 101100111101111)
29-byte telemetry packet, CRC-16/CCITT-FALSE
Byte-identical reference for C firmware.
"""

from __future__ import annotations
import struct
from dataclasses import dataclass
from typing import Optional

NETWORK_ID = 23023  # 0x59EF
PACKET_SIZE = 29
CRC_POLY = 0x1021
CRC_INIT = 0xFFFF

def crc16_ccitt_false(data: bytes) -> int:
    """CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no xorout, no reflect)."""
    crc = CRC_INIT
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ CRC_POLY) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


@dataclass
class TelemetryPacket:
    """
    29-byte fixed layout:
    0-1   : Network ID (uint16 BE) = 23023
    2-5   : Mote ID (uint32 BE)
    6-7   : Sequence (uint16 BE)
    8     : Flags (bit0=tamper, bit1=low_batt, bit2-7=reserved)
    9-10  : Temperature (int16 BE, 0.01 °C)
    11-12 : Humidity (uint16 BE, 0.01 %RH)
    13-14 : Pressure (uint16 BE, 0.1 hPa, offset 9000)
    15-16 : Gas (uint16 BE, arbitrary units)
    17-18 : Battery mV (uint16 BE)
    19-20 : SF / TX Power (uint8 SF, uint8 TX dBm)
    21-26 : Reserved / future
    27-28 : CRC-16 (uint16 BE)
    """
    mote_id: int
    sequence: int
    flags: int = 0
    temperature_c: float = 0.0
    humidity_pct: float = 0.0
    pressure_hpa: float = 1013.25
    gas: int = 0
    battery_mv: int = 3000
    sf: int = 9
    tx_power_dbm: int = 14

    def pack(self) -> bytes:
        temp = int(round(self.temperature_c * 100))
        hum = int(round(self.humidity_pct * 100))
        press = int(round((self.pressure_hpa - 900.0) * 10))  # offset 900 hPa
        if not (0 <= press <= 65535):
            press = max(0, min(65535, press))

        body = struct.pack(
            ">HIHBhhhHHBB6s",
            NETWORK_ID,                     # 0-1
            self.mote_id & 0xFFFFFFFF,      # 2-5
            self.sequence & 0xFFFF,         # 6-7
            self.flags & 0xFF,              # 8
            temp,                           # 9-10
            hum,                            # 11-12
            press,                          # 13-14
            self.gas & 0xFFFF,              # 15-16
            self.battery_mv & 0xFFFF,       # 17-18
            self.sf & 0xFF,                 # 19
            self.tx_power_dbm & 0xFF,       # 20
            b"\x00" * 6,                    # 21-26 reserved
        )
        assert len(body) == 27
        crc = crc16_ccitt_false(body)
        return body + struct.pack(">H", crc)

    @classmethod
    def unpack(cls, data: bytes) -> Optional["TelemetryPacket"]:
        if len(data) != PACKET_SIZE:
            return None
        body, crc_bytes = data[:27], data[27:29]
        expected_crc = struct.unpack(">H", crc_bytes)[0]
        if crc16_ccitt_false(body) != expected_crc:
            return None

        (
            net_id, mote_id, seq, flags,
            temp, hum, press, gas, batt,
            sf, txp, _reserved
        ) = struct.unpack(">HIHBhhhHHBB6s", body)

        if net_id != NETWORK_ID:
            return None

        return cls(
            mote_id=mote_id,
            sequence=seq,
            flags=flags,
            temperature_c=temp / 100.0,
            humidity_pct=hum / 100.0,
            pressure_hpa=(press / 10.0) + 900.0,
            gas=gas,
            battery_mv=batt,
            sf=sf,
            tx_power_dbm=txp,
        )

    def is_tamper(self) -> bool:
        return bool(self.flags & 0x01)

    def is_low_battery(self) -> bool:
        return bool(self.flags & 0x02)


def airtime_ms(sf: int, payload_bytes: int = 29, bw_khz: int = 125) -> float:
    """Approximate LoRa time-on-air in ms (Semtech AN1200.13 simplified)."""
    if sf < 7 or sf > 12:
        sf = 9
    t_sym = (2 ** sf) / (bw_khz * 1000.0) * 1000.0  # ms
    # preamble + payload estimate
    de = 1 if sf >= 11 else 0
    pl = payload_bytes
    payload_symb = 8 + max(
        int((8 * pl - 4 * sf + 28 + 16) / (4 * (sf - 2 * de)) + 0.999) * 5,
        0
    )
    t_preamble = (8 + 4.25) * t_sym
    return t_preamble + payload_symb * t_sym


if __name__ == "__main__":
    pkt = TelemetryPacket(
        mote_id=42,
        sequence=1,
        temperature_c=23.45,
        humidity_pct=55.5,
        pressure_hpa=1012.3,
        battery_mv=2950,
        sf=9,
        tx_power_dbm=14,
    )
    raw = pkt.pack()
    print(f"Packed {len(raw)} bytes: {raw.hex()}")
    restored = TelemetryPacket.unpack(raw)
    print(f"Restored: mote={restored.mote_id} seq={restored.sequence} "
          f"T={restored.temperature_c:.2f} SF={restored.sf}")
    print(f"Airtime SF9 ≈ {airtime_ms(9):.1f} ms")
    print(f"Airtime SF12 ≈ {airtime_ms(12):.1f} ms")
    print("Packet core OK")
