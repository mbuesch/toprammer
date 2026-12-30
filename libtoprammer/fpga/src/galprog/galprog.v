/*
 *   TOP2049 Open Source programming suite
 *
 *   Generic serial GAL programming interface (GAL22V10 and similar)
 *   FPGA bottomhalf implementation
 *
 *   Copyright (c) 2026 Michael Buesch <m@bues.ch>
 *
 *   This program is free software; you can redistribute it and/or modify
 *   it under the terms of the GNU General Public License as published by
 *   the Free Software Foundation; either version 2 of the License, or
 *   (at your option) any later version.
 *
 *   This program is distributed in the hope that it will be useful,
 *   but WITHOUT ANY WARRANTY; without even the implied warranty of
 *   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *   GNU General Public License for more details.
 *
 *   You should have received a copy of the GNU General Public License along
 *   with this program; if not, write to the Free Software Foundation, Inc.,
 *   51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
 */

/*
 * This design does not know anything about a specific GAL.
 * The host assigns a function to each ZIF pin and then runs commands.
 * All device specific parameters and sequences are implemented in software.
 *
 * Only ZIF pins 11 to 38 can be assigned (pin index 0 to 27).
 * That is enough for all DIP packages up to DIP28.
 *
 * Write registers:
 *   0: Run command. Bits 1-0: command, bits 4-2: number of bits minus one.
 *        0 = Set SCLK/SDIN/STB levels to data register bits 0/1/2.
 *        1 = Shift 1-8 bits of the data register out to SDIN (LSB first).
 *        2 = Shift 1-8 bits from SDOUT into the read register.
 *            The bits are shifted in from the MSB side.
 *            So the first received bit is the lowest of the received bits.
 *        3 = Pulse /STB low for 'data register' milliseconds (0 = 4 us).
 *   1: Data register
 *   2: Set pin function. Bits 4-0: pin index, bits 7-5: function.
 *        0 = High-Z, 1 = low, 4 = SCLK, 5 = SDIN, 6 = STB, 7 = high
 *   3: SDOUT pin index
 *
 * Read registers:
 *   0: Read register
 *   1: Status. Bit 0: busy.
 */

`include "common.vh"

`define CMD_SET		2'd0
`define CMD_SEND	2'd1
`define CMD_RECV	2'd2
`define CMD_STROBE	2'd3

`BOTTOMHALF_BEGIN(galprog, 13, 1)
	reg [7:0] data_reg;	/* Host data register */
	reg [4:0] sdout_select;

	/* Serial signals */
	reg sclk;
	reg sdin;
	reg stb;
	wire sdout;

	reg [7:0] read_reg;
	reg [2:0] bit_count;
	reg [7:0] msec_count;

	/* The assignable ZIF pins */
	wire [27:0] gal_pins;
	assign gal_pins = zif[38:11];
	assign sdout = gal_pins[sdout_select];

	`INITIAL_BEGIN
		data_reg <= 0;
		sdout_select <= 0;
		sclk <= 0;
		sdin <= 0;
		stb <= 1;
		read_reg <= 0;
		bit_count <= 0;
		msec_count <= 0;
	`INITIAL_END

	`ASYNCPROC_BEGIN
		if (`CMD_IS_RUNNING) begin
			case (__cmd[1:0])
			`CMD_SET: begin
				sclk <= data_reg[0];
				sdin <= data_reg[1];
				stb <= data_reg[2];
				`UDELAY(4)
				`CMD_FINISH
			end
			`CMD_SEND: begin
				case (`CMD_STATE)
				0: begin
					bit_count <= 0;
					`CMD_STATE_SET(1)
				end
				1: begin
					sdin <= data_reg[bit_count];
					`UDELAY(4)
					`CMD_STATE_SET(2)
				end
				2: begin
					sclk <= 1;
					`UDELAY(4)
					`CMD_STATE_SET(3)
				end
				3: begin
					sclk <= 0;
					`UDELAY(4)
					bit_count <= bit_count + 1;
					if (bit_count == __cmd[4:2]) begin
						`CMD_FINISH
					end else begin
						`CMD_STATE_SET(1)
					end
				end
				endcase
			end
			`CMD_RECV: begin
				case (`CMD_STATE)
				0: begin
					bit_count <= 0;
					`UDELAY(4)
					`CMD_STATE_SET(1)
				end
				1: begin
					/* Sample before the rising SCLK edge,
					 * which shifts out the next bit. */
					read_reg <= {sdout, read_reg[7:1]};
					sclk <= 1;
					`UDELAY(4)
					`CMD_STATE_SET(2)
				end
				2: begin
					sclk <= 0;
					`UDELAY(4)
					bit_count <= bit_count + 1;
					if (bit_count == __cmd[4:2]) begin
						`CMD_FINISH
					end else begin
						`CMD_STATE_SET(1)
					end
				end
				endcase
			end
			`CMD_STROBE: begin
				case (`CMD_STATE)
				0: begin
					stb <= 0;
					msec_count <= data_reg;
					if (data_reg == 0) begin
						`UDELAY(4)
						`CMD_STATE_SET(2)
					end else begin
						`CMD_STATE_SET(1)
					end
				end
				1: begin
					`UDELAY(1000)
					msec_count <= msec_count - 1;
					if (msec_count == 1) begin
						`CMD_STATE_SET(2)
					end
				end
				2: begin
					stb <= 1;
					`UDELAY(4)
					`CMD_FINISH
				end
				endcase
			end
			endcase
		end
	`ASYNCPROC_END

	`DATAWRITE_BEGIN
		`ADDR(0): begin
			`CMD_RUN(in_data)
		end
		`ADDR(1): begin
			data_reg <= in_data;
		end
		`ADDR(3): begin
			sdout_select <= in_data[4:0];
		end
	`DATAWRITE_END

	`DATAREAD_BEGIN
		`ADDR(0): begin
			out_data <= read_reg;
		end
		`ADDR(1): begin
			out_data <= 0;
			out_data[0] <= `CMD_IS_RUNNING;
		end
	`DATAREAD_END

	/* Sources selected by function bits 1-0, if function bit 2 is set. */
	wire [3:0] sources;
	assign sources = {high, stb, sdin, sclk};

	/* Assignable pins: ZIF 11-38 */
	genvar i;
	generate
		for (i = 0; i < 28; i = i + 1) begin : pin
			reg [2:0] func;
			wire out, outen;

			initial func = 0;

			always @(posedge __write) begin
				if (__addr_latch == `ADDR(2) && in_data[4:0] == i)
					func <= in_data[7:5];
			end

			assign out = func[2] && sources[func[1:0]];
			assign outen = func[2] || func[0];

			bufif1(zif[11 + i], out, outen);
		end
	endgenerate

	`ZIF_UNUSED(1) `ZIF_UNUSED(2) `ZIF_UNUSED(3) `ZIF_UNUSED(4)
	`ZIF_UNUSED(5) `ZIF_UNUSED(6) `ZIF_UNUSED(7) `ZIF_UNUSED(8)
	`ZIF_UNUSED(9) `ZIF_UNUSED(10) `ZIF_UNUSED(39) `ZIF_UNUSED(40)
	`ZIF_UNUSED(41) `ZIF_UNUSED(42) `ZIF_UNUSED(43) `ZIF_UNUSED(44)
	`ZIF_UNUSED(45) `ZIF_UNUSED(46) `ZIF_UNUSED(47) `ZIF_UNUSED(48)
`BOTTOMHALF_END
