"""
#    TOP2049 Open Source programming suite
#
#    Lattice GAL22V10D DIP24 support
#
#    Copyright (c) 2026 Michael Buesch <m@bues.ch>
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

from .gal_common import *


class Chip_gal22v10dip24(Chip_GALCommon):
	def __init__(self):
		Chip_GALCommon.__init__(self, GALSpec(
			name = "GAL22V10",
			ids = (0x48, 0x49),
			nrPins = 24,
			rows = 44,
			rowBits = 132,
			# The configuration bit pairs are swapped.
			cfgMap = tuple(i ^ 1 for i in range(20)),
			uesBits = 64,
			uesRow = 44,
			cfgRow = 16,
			eraseRow = 61,
			pesRow = 58,
			pinPV = 3,
			pinsRA = (4, 5, 6, 7, 8, 9),
			pinSCLK = 10,
			pinSDIN = 11,
			pinSTB = 13,
			pinSDOUT = 14,
			pinVPP = 2,
			pinVCC = 24,
			pinGND = 12,
			pinsInputLow = (1,),
			pinsEditLow = (15, 16, 17, 18, 19, 20, 21, 22, 23),
		))


ChipDescription(
	Chip_gal22v10dip24,
	chipID = "gal22v10dip24",
	bitfile = "galprog",
	runtimeID = (13, 1),
	chipType = ChipDescription.TYPE_GAL,
	description = "GAL22V10D",
	chipVendors = ("Lattice",),
	packages = (("DIP24", ""),),
	chipOptions = (
		ChipOptionFloat("vpp_voltage",
				"Override the programming voltage from the "
				"electronic signature",
				minVal = 9.0, maxVal = 16.5),
	),
)
