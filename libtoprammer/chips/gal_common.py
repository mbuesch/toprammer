"""
#    TOP2049 Open Source programming suite
#
#    Generic serial GAL programming support (GAL22V10 and similar)
#
#    Copyright (c) 2026 Michael Buesch <m@bues.ch>
#
#    The programming protocol information is based on the
#    "afterburner" GAL programmer project by ole00:
#    https://github.com/ole00/afterburner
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

from ..chip import *
from ..jedec import JedecFile


class GALSpec(object):
	"""Device description of a serially programmed GAL.

	The fuse map is organized as follows:
	The fuse array consists of 'rows' rows of 'rowBits' bits each.
	Array fuse number = rows * bit + row.
	The configuration fuses follow the array, followed by the
	User Electronic Signature (UES).

	All pin numbers are DIP package pin numbers."""

	def __init__(self, name, ids, nrPins,
		     rows, rowBits, cfgMap, uesBits,
		     uesRow, cfgRow, eraseRow, pesRow,
		     pinPV, pinsRA, pinSCLK, pinSDIN, pinSTB, pinSDOUT,
		     pinVPP, pinVCC, pinGND, pinsInputLow, pinsEditLow):
		self.name = name
		self.ids = ids			# Valid PES device ID bytes
		self.nrPins = nrPins
		self.rows = rows
		self.rowBits = rowBits
		self.cfgMap = cfgMap		# Shift order -> cfg fuse offset
		self.uesBits = uesBits
		self.uesRow = uesRow
		self.cfgRow = cfgRow
		self.eraseRow = eraseRow	# Erase, but keep the PES
		self.pesRow = pesRow
		self.pinPV = pinPV
		self.pinsRA = pinsRA		# RA0 first
		self.pinSCLK = pinSCLK
		self.pinSDIN = pinSDIN
		self.pinSTB = pinSTB
		self.pinSDOUT = pinSDOUT
		self.pinVPP = pinVPP
		self.pinVCC = pinVCC
		self.pinGND = pinGND
		self.pinsInputLow = pinsInputLow  # Inputs that are always low
		self.pinsEditLow = pinsEditLow	  # Outputs, low in edit mode only

		self.cfgBase = rows * rowBits
		self.uesBase = self.cfgBase + len(cfgMap)
		self.nrFuses = self.uesBase + uesBits


class Chip_GALCommon(Chip):
	"""Common implementation for serially programmed GALs.
	Uses the 'galprog' bitfile.
	The chip image is a JEDEC file."""

	# FPGA commands
	CMD_SET		= 0
	CMD_SEND	= 1
	CMD_RECV	= 2
	CMD_STROBE	= 3

	# FPGA pin functions
	FUNC_Z		= 0
	FUNC_LOW	= 1
	FUNC_SCLK	= 4
	FUNC_SDIN	= 5
	FUNC_STB	= 6
	FUNC_HIGH	= 7

	ZIF_FIRST	= 11	# First assignable ZIF pin
	BIT_USEC	= 12	# FPGA time per shifted bit

	PES_BYTES	= 10
	MANUF_NATIONAL	= 0x8F
	PES_READ_VPP	= 11.5
	# Program pulse durations (in ms) of PES algorithm 5
	PES_PULSE_MS	= (1, 2, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 200)

	def __init__(self, spec):
		Chip.__init__(self,
			      chipPackage = "DIP%d" % spec.nrPins,
			      chipPinVCC = spec.pinVCC,
			      chipPinsVPP = spec.pinVPP,
			      chipPinGND = spec.pinGND)
		self.spec = spec

	# ---- Low level FPGA access ----

	def __zifIndex(self, packagePin):
		# The chip is inserted at the bottom end of the ZIF socket.
		return packagePin + (24 - self.spec.nrPins // 2) - self.ZIF_FIRST

	def __setPin(self, packagePin, func):
		self.top.cmdFPGAWrite(2, self.__zifIndex(packagePin) | (func << 5))

	def __setPinBit(self, packagePin, bit):
		self.__setPin(packagePin, self.FUNC_HIGH if bit else self.FUNC_LOW)

	def __command(self, command, data=0, nrBits=0, seconds=0.000004):
		self.top.cmdFPGAWrite(1, data)
		self.top.cmdFPGAWrite(0, command | (max(nrBits - 1, 0) << 2))
		self.top.cmdDelay(seconds + 0.000004)

	def __setLevels(self, sclk, sdin, stb=1):
		self.__command(self.CMD_SET, sclk | (sdin << 1) | (stb << 2))

	def __sendBits(self, bits):
		for i in range(0, len(bits), 8):
			chunk = bits[i : i + 8]
			self.__command(self.CMD_SEND,
				       data = sum(b << n for n, b in enumerate(chunk)),
				       nrBits = len(chunk),
				       seconds = len(chunk) * self.BIT_USEC / 1000000)

	def __receiveBits(self, nrBits):
		chunks = [ min(8, nrBits - i) for i in range(0, nrBits, 8) ]
		for chunk in chunks:
			self.__command(self.CMD_RECV, nrBits = chunk,
				       seconds = (chunk + 1) * self.BIT_USEC / 1000000)
			self.top.cmdFPGARead(0)
		data = self.top.cmdReadBufferReg(len(chunks))
		# The received bits are left aligned in the bytes.
		return [ (byte2int(data[i // 8]) >> (8 - chunks[i // 8] + i % 8)) & 1
			 for i in range(nrBits) ]

	def __strobe(self, msec=0):
		self.__command(self.CMD_STROBE, data = msec,
			       seconds = (msec * 1.01 / 1000) + 0.000016)

	# ---- GAL primitives ----

	def __setRA(self, row):
		for i, pin in enumerate(self.spec.pinsRA):
			self.__setPinBit(pin, (row >> i) & 1)

	def __setPV(self, programMode):
		self.__setPinBit(self.spec.pinPV, programMode)

	def __sendRowAddress(self, row):
		self.__sendBits([ (row >> i) & 1 for i in range(6) ])
		self.__setLevels(sclk=0, sdin=0)

	def __strobeReadRow(self, row):
		self.__setRA(0)
		self.__sendRowAddress(row)
		self.__strobe()

	def __programPulse(self, msec):
		self.__setPV(1)
		self.__strobe(msec)
		self.__setPV(0)

	def __turnOn(self, vpp):
		spec = self.spec

		self.top.cmdSetVCCVoltage(5)
		self.top.cmdSetVPPVoltage(5)
		self.applyVPP(False)
		self.applyGND(True)
		self.applyVCC(True)

		self.__setPV(0)
		self.__setRA(0x3F)
		self.__setLevels(sclk=1, sdin=1)
		self.__setPin(spec.pinSCLK, self.FUNC_SCLK)
		self.__setPin(spec.pinSDIN, self.FUNC_SDIN)
		self.__setPin(spec.pinSTB, self.FUNC_STB)
		self.__setPin(spec.pinSDOUT, self.FUNC_Z)
		self.top.cmdFPGAWrite(3, self.__zifIndex(spec.pinSDOUT))
		for pin in spec.pinsInputLow:
			self.__setPin(pin, self.FUNC_LOW)
		self.top.cmdDelay(0.1)
		self.__setLevels(sclk=0, sdin=1)

		# Enter edit mode
		self.top.cmdSetVPPVoltage(vpp)
		self.applyVPP(True)
		self.top.cmdDelay(0.02)
		# The GAL outputs are now disabled.
		for pin in spec.pinsEditLow:
			self.__setPin(pin, self.FUNC_LOW)

	def __turnOff(self):
		spec = self.spec

		self.top.cmdDelay(0.1)
		self.__setPV(0)
		self.__setRA(0x3F)
		self.__setLevels(sclk=0, sdin=1)
		# Release the GAL outputs before leaving edit mode.
		for pin in spec.pinsEditLow:
			self.__setPin(pin, self.FUNC_Z)
		self.top.cmdSetVPPVoltage(5)
		self.top.cmdDelay(0.02)
		self.applyVPP(False)
		self.__setPV(1)
		self.top.cmdDelay(0.002)

		self.shutdownChip()
		self.top.cmdDelay(0.1)
		self.top.flushCommands()

	def shutdownChip(self):
		for pin in range(1, self.spec.nrPins + 1):
			self.__setPin(pin, self.FUNC_Z)
		self.applyVPP(False)
		GenericAlgorithms(self).simpleVoltageShutdown()

	# ---- Programmer Electronic Signature ----

	def __readPES(self):
		self.__turnOn(self.PES_READ_VPP)
		self.__strobeReadRow(self.spec.pesRow)
		self.__setLevels(sclk=0, sdin=0)
		bits = self.__receiveBits(self.PES_BYTES * 8)
		self.__turnOff()
		return bytes(sum(bits[i + n] << n for n in range(8))
			     for i in range(0, len(bits), 8))

	def __decodePES(self, pes):
		"""Returns (vpp, programMsec, eraseMsec) or None, if unknown."""
		algo = pes[1] & 0x0F
		national = (pes[3] == self.MANUF_NATIONAL)
		if algo == 5:
			index = (((pes[5] << 8) | pes[4]) >> 5) & 15
			if index >= len(self.PES_PULSE_MS):
				return None
			vpp = (2 * ((pes[5] >> 1) & 31) + 20) / 4
			progMsec = self.PES_PULSE_MS[index]
			eraseMsec = (25 << ((pes[4] >> 2) & 7)) // 2
		else:
			table = {
				0 : (16.5, 10),
				1 : (15.75, 100),
				2 : (15.0 if national else 14.5, 40),
				3 : (14.0, 100),
			}
			if algo not in table:
				return None
			vpp, progMsec = table[algo]
			eraseMsec = 50 if national else 100
		# Like afterburner, program with 1 V less than specified.
		return (vpp - 1.0, progMsec, eraseMsec)

	def __getProgramParameters(self):
		"""Identify the chip and get the programming parameters."""
		pes = self.__readPES()
		self.printDebug("PES: %s" % " ".join("%02X" % b for b in pes))

		params = None
		if pes[2] in self.spec.ids:
			params = self.__decodePES(pes)
		if params is None:
			# This raises an exception, unless the user forces it.
			self.throwError("Unsupported or missing chip. Expected a %s, "
					"but the electronic signature is: %s" %\
					(self.spec.name,
					 " ".join("%02X" % b for b in pes)))
			params = (11.0, 80, 100)
		vpp, progMsec, eraseMsec = params

		vpp = self.getChipOptionValue("vpp_voltage", default=vpp)
		if not 9.0 <= vpp <= 16.5:
			self.throwError("VPP voltage %.2f V is out of range" % vpp,
					always=True)
		self.printInfo("VPP = %.2f V, program pulse = %d ms, "
			       "erase pulse = %d ms" % (vpp, progMsec, eraseMsec))
		return (vpp, progMsec, min(eraseMsec, 255))

	def readSignature(self):
		return self.__readPES()

	# ---- Fuse map access ----

	def __readFuses(self, vpp):
		spec = self.spec
		fuses = [ 0 ] * spec.nrFuses

		self.__turnOn(vpp)
		self.progressMeterInit("Reading GAL", spec.rows)
		for row in range(spec.rows):
			self.progressMeter(row)
			self.__strobeReadRow(row)
			fuses[row : spec.cfgBase : spec.rows] = \
				self.__receiveBits(spec.rowBits)
		# User Electronic Signature
		self.__strobeReadRow(spec.uesRow)
		fuses[spec.uesBase : ] = self.__receiveBits(spec.uesBits)
		# Configuration bits
		self.__setRA(spec.cfgRow)
		self.__strobe(1)
		for offset, bit in zip(spec.cfgMap,
				       self.__receiveBits(len(spec.cfgMap))):
			fuses[spec.cfgBase + offset] = bit
		self.progressMeterFinish()
		self.__turnOff()

		return fuses

	def __writeFuses(self, fuses, vpp, progMsec):
		spec = self.spec

		self.__turnOn(vpp)
		self.__setRA(0)
		self.progressMeterInit("Writing GAL", spec.rows)
		for row in range(spec.rows):
			self.progressMeter(row)
			self.__sendBits(fuses[row : spec.cfgBase : spec.rows])
			self.__sendRowAddress(row)
			self.__programPulse(progMsec)
		# User Electronic Signature, padded to the row length
		self.__sendBits(fuses[spec.uesBase : ] +
				[ 1 ] * (spec.rowBits - spec.uesBits))
		self.__sendRowAddress(spec.uesRow)
		self.__programPulse(progMsec)
		# Configuration bits
		self.__setRA(spec.cfgRow)
		self.__sendBits([ fuses[spec.cfgBase + o] for o in spec.cfgMap ])
		self.__programPulse(progMsec)
		self.progressMeterFinish()
		self.__turnOff()

	def __erase(self, vpp, eraseMsec):
		self.__turnOn(vpp)
		self.__setPV(1)
		self.__setRA(self.spec.eraseRow)
		self.__strobe(eraseMsec)
		self.__setPV(0)
		self.__turnOff()

	def erase(self):
		vpp, progMsec, eraseMsec = self.__getProgramParameters()
		self.__erase(vpp, eraseMsec)

	def readEEPROM(self):
		vpp = self.__getProgramParameters()[0]
		jedec = JedecFile(self.__readFuses(vpp))
		return jedec.generate("%s fuse map read by toprammer" % self.spec.name,
				      nrPins = self.spec.nrPins,
				      lineLength = self.spec.rows)

	def __parseImage(self, image):
		spec = self.spec
		jedec = JedecFile.parse(image)
		fuses = jedec.fuses
		if len(fuses) == spec.uesBase:
			# The file does not include the UES. Leave it erased.
			fuses = fuses + [ 1 ] * spec.uesBits
		if len(fuses) != spec.nrFuses:
			raise TOPException("The JEDEC file has %d fuses, but the "
				"%s has %d fuses. Is it for a different chip?" %\
				(len(jedec.fuses), spec.name, spec.nrFuses))
		if jedec.securityFuse:
			self.printWarning("The JEDEC file requests the security "
				"fuse (G1). Programming it is not supported.")
		return fuses

	def writeEEPROM(self, image):
		# Check the file before touching the chip.
		fuses = self.__parseImage(image)

		vpp, progMsec, eraseMsec = self.__getProgramParameters()
		self.__erase(vpp, eraseMsec)
		self.__writeFuses(fuses, vpp, progMsec)

		readFuses = self.__readFuses(vpp)
		errors = [ i for i in range(len(fuses)) if fuses[i] != readFuses[i] ]
		if errors:
			self.throwError("Verification failed. %d fuses differ. "
					"First bad fuse: %d" % (len(errors), errors[0]))
