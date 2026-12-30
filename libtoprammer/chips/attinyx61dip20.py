"""
#    TOP2049 Open Source programming suite
#
#    Atmel ATtiny261/461/861 DIP20 support
#
#    Copyright (c) 2009-2026 Michael Buesch <m@bues.ch>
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


class Chip_ATTinyX61DIP20(Chip_ATMega_common):
	pageDataAutoLatch = True

	def __init__(self, signature, flashPageSize, flashPages, eepromPages):
		Chip_ATMega_common.__init__(self,
			chipPackage = "DIP20",
			chipPinVCC = 5,
			chipPinsVPP = 10,
			chipPinGND = 6,
			signature = signature,
			flashPageSize = flashPageSize,
			flashPages = flashPages,
			eepromPageSize = 4,
			eepromPages = eepromPages,
			fuseBytes = 3)

	def _enterParallelProgrammingMode(self):
		self.applyVPP(False)
		self.applyVCC(False)
		self.applyGND(True)
		self.top.cmdFPGAWrite(0x11, 0x05)
		self.top.cmdFPGAWrite(0x10, 0)
		for pin in (2, 3, 4, 5, 6, 7):
			self.top.cmdFPGAWrite(0x12, pin)
		self.top.cmdSetVCCVoltage(5)
		self.top.cmdSetVPPVoltage(12)
		self.top.hostDelay(0.1)

		self.top.cmdFPGAWrite(0x11, 0x01)
		self.applyVCC(True)
		self.top.hostDelay(0.01)
		for _ in range(6):
			self.top.cmdFPGAWrite(0x12, 0x87)
			self.top.cmdFPGAWrite(0x12, 0x07)
		self.top.cmdFPGAWrite(0x11, 0)
		self.applyVPP(True)
		self.top.hostDelay(0.01)
		self.top.cmdFPGAWrite(0x12, 0x83)
		self.top.cmdFPGAWrite(0x12, 0x82)


class Chip_ATTiny261DIP20(Chip_ATTinyX61DIP20):
	def __init__(self):
		Chip_ATTinyX61DIP20.__init__(self, b"\x1E\x91\x0C", 16, 64, 32)


class Chip_ATTiny461DIP20(Chip_ATTinyX61DIP20):
	def __init__(self):
		Chip_ATTinyX61DIP20.__init__(self, b"\x1E\x92\x08", 32, 64, 64)


class Chip_ATTiny861DIP20(Chip_ATTinyX61DIP20):
	def __init__(self):
		Chip_ATTinyX61DIP20.__init__(self, b"\x1E\x93\x0D", 32, 128, 128)


for chipClass, chipID, description in (
	(Chip_ATTiny261DIP20, "attiny261dip20", "ATtiny261/261A"),
	(Chip_ATTiny461DIP20, "attiny461dip20", "ATtiny461/461A"),
	(Chip_ATTiny861DIP20, "attiny861dip20", "ATtiny861/861A"),
):
	ChipDescription(
		chipClass,
		chipID = chipID,
		bitfile = "attiny26dip20",
		runtimeID = (0x0002, 0x01),
		chipVendors = "Atmel",
		description = description,
		packages = ( ("DIP20", ""), )
	)
