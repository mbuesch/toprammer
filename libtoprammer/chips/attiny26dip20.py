"""
#    TOP2049 Open Source programming suite
#
#    Atmel Tiny26 DIP20 support
#
#    Copyright (c) 2009-2010 Michael Buesch <m@bues.ch>
#
#    This program is free software; you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation; either version 2 of the License, or
#    (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License along
#    with this program; if not, write to the Free Software Foundation, Inc.,
#    51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
"""

from .atmega_common import *


class Chip_ATTiny26DIP20(Chip_ATMega_common):
	pageDataAutoLatch = True

	def __init__(self):
		Chip_ATMega_common.__init__(self,
			chipPackage = "DIP20",
			chipPinVCC = 5,
			chipPinsVPP = 10,
			chipPinGND = 6,
			signature = b"\x1E\x91\x09",
			flashPageSize = 16,
			flashPages = 64,
			eepromPageSize = 4,
			eepromPages = 32,
			fuseBytes = 2)

	def _enterParallelProgrammingMode(self):
		if self.top.hw.synchronous:
			self.throwError("ATtiny26 programming requires command queuing.", always=True)
		vccLayout, _ = self.generator.getVCCLayout()
		vppLayouts = self.generator.getVPPLayouts()
		if len(vppLayouts) != 1:
			self.throwError("ATtiny26 requires a single RESET voltage layout.", always=True)
		vppLayout, _ = vppLayouts[0]

		self.applyVPP(False)
		self.applyVCC(False)
		self.applyGND(True)

		# Discharge VCC and RESET while their supply routes are disconnected.
		self.top.cmdFPGAWrite(0x11, 0x05)
		self.top.cmdFPGAWrite(0x10, 0)
		for pin in (2, 3, 4, 5, 6, 7):
			self.top.cmdFPGAWrite(0x12, pin)
		self.top.cmdSetVCCVoltage(5)
		self.top.cmdSetVPPVoltage(5)
		self.top.hostDelay(0.1)

		# These commands and their on-device delays must fit in one USB packet.
		self.top.cmdFPGAWrite(0x11, 0x01)
		self.top.hw.queueVCCLayout(vccLayout)
		self.top.cmdDelay(0.001)
		self.top.cmdFPGAWrite(0x11, 0)
		self.top.hw.queueVPPLayout(vppLayout)
		self.top.cmdDelay(0.001)
		self.top.cmdSetVPPVoltage(12)
		self.top.hostDelay(0.01)

		self.top.cmdFPGAWrite(0x12, 0x83) # WR high
		self.top.cmdFPGAWrite(0x12, 0x82) # OE high

ChipDescription(
	Chip_ATTiny26DIP20,
	bitfile = "attiny26dip20",
	runtimeID = (0x0002, 0x01),
	chipVendors = "Atmel",
	description = "AtTiny26",
	packages = ( ("DIP20", ""), ),
	comment = "Special ZIF position; VCC-to-AVCC jumper (ZIF pins 32 and 16) required"
)
