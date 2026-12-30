"""
#    TOP2049 Open Source programming suite
#
#    JEDEC (JESD3) fuse map file format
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

import re

from .util import *

STX = "\x02"
ETX = "\x03"


class JedecFile(object):
	"""JEDEC fuse map.
	fuses is a list of 0/1 integers, indexed by the fuse number."""

	def __init__(self, fuses, securityFuse=False):
		self.fuses = fuses
		self.securityFuse = securityFuse

	@staticmethod
	def checksum(fuses):
		"""Calculate the fuse checksum."""
		return sum(bit << (i % 8) for i, bit in enumerate(fuses)) & 0xFFFF

	@classmethod
	def parse(cls, data):
		"""Parse the contents (bytes) of a JEDEC file."""
		try:
			text = data.decode("latin_1")
			if STX in text:
				text = text[text.index(STX) + 1 : ]
			text = text.split(ETX)[0]
			fields = [ f.strip() for f in text.split("*") ]

			# The first field is the free form design specification.
			if not re.match(r"^(QF\d+|QP\d+|F[01]|G[01]|L\d+\s[01\s]+)$",
					fields[0]):
				fields = fields[1:]

			nrFuses, default, checksum, security = None, None, None, False
			lists = []
			for field in fields:
				if field.startswith("QF"):
					nrFuses = int(field[2:])
				elif field.startswith("F"):
					default = int(field[1:])
				elif field.startswith("G"):
					security = bool(int(field[1:]))
				elif field.startswith("C"):
					checksum = int(field[1:], 16)
				elif field.startswith("L"):
					addr, bits = field[1:].split(None, 1)
					lists.append((int(addr), "".join(bits.split())))
		except ValueError as e:
			raise TOPException("JEDEC: Invalid file format")

		if not nrFuses or not 0 < nrFuses <= 0x100000:
			raise TOPException("JEDEC: Missing or invalid fuse count (QF)")
		if default not in (None, 0, 1):
			raise TOPException("JEDEC: Invalid default fuse state (F)")
		fuses = [ default ] * nrFuses
		for addr, bits in lists:
			if addr + len(bits) > nrFuses:
				raise TOPException("JEDEC: Fuse list exceeds fuse count")
			if bits.strip("01"):
				raise TOPException("JEDEC: Invalid fuse value in list")
			fuses[addr : addr + len(bits)] = [ int(b) for b in bits ]
		if None in fuses:
			raise TOPException("JEDEC: Fuse %d is not specified and there "
					   "is no default (F)" % fuses.index(None))
		if checksum is not None and checksum != cls.checksum(fuses):
			raise TOPException("JEDEC: Fuse checksum mismatch "
					   "(file: %04X, calculated: %04X)" %\
					   (checksum, cls.checksum(fuses)))
		return cls(fuses, security)

	def generate(self, header, nrPins, lineLength):
		"""Generate the contents (bytes) of a JEDEC file."""
		lines = [ STX + header + "*",
			  "QP%d*" % nrPins,
			  "QF%d*" % len(self.fuses),
			  "G%d*" % int(self.securityFuse),
			  "F0*" ]
		for i in range(0, len(self.fuses), lineLength):
			bits = "".join(str(b) for b in self.fuses[i : i + lineLength])
			lines.append("L%05d %s*" % (i, bits))
		lines.append("C%04X*" % self.checksum(self.fuses))
		text = "\n".join(lines) + "\n" + ETX
		data = text.encode("latin_1")
		return data + ("%04X" % (sum(data) & 0xFFFF)).encode("latin_1")
