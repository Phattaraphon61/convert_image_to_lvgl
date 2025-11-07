#!/usr/bin/env python3
"""
Convert image to LVGL compatible C array format
"""
import struct
import sys

def convert_bmp_to_lvgl_bin(bmp_file, output_file):
    """Convert BMP to LVGL binary format (RGB565)"""
    
    with open(bmp_file, 'rb') as f:
        # Read BMP header
        header = f.read(54)
        
        # Parse BMP header
        if header[0:2] != b'BM':
            print("Not a valid BMP file")
            return False
        
        # BMP width and height are signed integers
        width = struct.unpack('<i', header[18:22])[0]
        height = struct.unpack('<i', header[22:26])[0]
        bpp = struct.unpack('<H', header[28:30])[0]
        data_offset = struct.unpack('<I', header[10:14])[0]
        
        # Handle negative height (top-down BMP)
        if height < 0:
            height = -height
            flip = False
        else:
            flip = True
        
        print(f"BMP Info: {width}x{height}, {bpp}bpp, offset={data_offset}")
        
        # Seek to pixel data
        f.seek(data_offset)
        pixel_data = f.read()
        
        print(f"Pixel data size: {len(pixel_data)} bytes")
        
        print(f"Pixel data size: {len(pixel_data)} bytes")
        
        # Convert to RGB565 and flip vertically (BMP is bottom-up)
        rgb565_data = bytearray()
        
        if bpp == 24:
            # Calculate row size (BMP rows are padded to 4-byte boundary)
            row_size = ((width * 3 + 3) // 4) * 4
            
            if flip:
                range_y = range(height - 1, -1, -1)  # Bottom-up
            else:
                range_y = range(height)  # Top-down
            
            for y in range_y:
                row_offset = y * row_size
                for x in range(width):
                    pixel_offset = row_offset + x * 3
                    if pixel_offset + 2 < len(pixel_data):
                        b = pixel_data[pixel_offset]
                        g = pixel_data[pixel_offset + 1]
                        r = pixel_data[pixel_offset + 2]
                        
                        # Convert to RGB565 (16-bit) to match LV_COLOR_DEPTH 16
                        r5 = (r >> 3) & 0x1F  # 5 bits
                        g6 = (g >> 2) & 0x3F  # 6 bits
                        b5 = (b >> 3) & 0x1F  # 5 bits
                        rgb565 = (r5 << 11) | (g6 << 5) | b5
                        
                        # Swap bytes for LV_COLOR_16_SWAP = 1
                        rgb565_data.append((rgb565 >> 8) & 0xFF)  # High byte first
                        rgb565_data.append(rgb565 & 0xFF)         # Low byte
        elif bpp == 32:
            # 32-bit BGRA
            row_size = width * 4
            
            if flip:
                range_y = range(height - 1, -1, -1)
            else:
                range_y = range(height)
            
            for y in range_y:
                row_offset = y * row_size
                for x in range(width):
                    pixel_offset = row_offset + x * 4
                    if pixel_offset + 3 < len(pixel_data):
                        b = pixel_data[pixel_offset]
                        g = pixel_data[pixel_offset + 1]
                        r = pixel_data[pixel_offset + 2]
                        # a = pixel_data[pixel_offset + 3]  # Ignore alpha
                        
                        # Convert to RGB565 (16-bit) to match LV_COLOR_DEPTH 16
                        r5 = (r >> 3) & 0x1F  # 5 bits
                        g6 = (g >> 2) & 0x3F  # 6 bits
                        b5 = (b >> 3) & 0x1F  # 5 bits
                        rgb565 = (r5 << 11) | (g6 << 5) | b5
                        
                        # Swap bytes for LV_COLOR_16_SWAP = 1
                        rgb565_data.append((rgb565 >> 8) & 0xFF)  # High byte first
                        rgb565_data.append(rgb565 & 0xFF)         # Low byte
        
        # Create LVGL binary format with header
        # LVGL img header: cf (4 bytes) + w (4 bytes) + h (4 bytes) + reserved (4 bytes)
        lvgl_header = struct.pack('<IIII', 
            4,      # LV_IMG_CF_TRUE_COLOR (RGB565) to match LV_COLOR_DEPTH 16
            width,
            height,
            0       # reserved
        )
        
        # Write output file
        with open(output_file, 'wb') as out:
            out.write(lvgl_header)
            out.write(rgb565_data)
        
        print(f"Created LVGL binary: {output_file}")
        print(f"Size: {len(lvgl_header) + len(rgb565_data)} bytes")
        return True

if __name__ == '__main__':
    # Full screen size for ESP32 display
    import subprocess
    import os
    
    # Check which source file exists
    if os.path.exists('screenshot1_network.png'):
        source_file = 'screenshot1_network.png'
        # First resize PNG to 320x480 using sips
        print("Resizing to 320x480...")
        subprocess.run([
            'sips', '-z', '480', '320',
            source_file,
            '--out', 'screenshot1_fullscreen.png'
        ])
    elif os.path.exists('screenshot1_fullscreen.png'):
        print("Using existing screenshot1_fullscreen.png...")
        source_file = 'screenshot1_fullscreen.png'
    else:
        print("Error: No source image found!")
        sys.exit(1)
    
    # Convert to BMP
    print("Converting to BMP...")
    subprocess.run([
        'sips', '-s', 'format', 'bmp',
        'screenshot1_fullscreen.png',
        '--out', 'screenshot1_fullscreen.bmp'
    ])
    
    # Convert to LVGL binary
    print("Converting to LVGL binary...")
    convert_bmp_to_lvgl_bin('screenshot1_fullscreen.bmp', 'screenshot1_fullscreen.bin')
