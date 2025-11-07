#!/usr/bin/env python3
"""
Flask web application for converting images to LVGL binary format
"""
from flask import Flask, render_template, request, send_file, jsonify
from werkzeug.utils import secure_filename
import os
import struct
import subprocess
from PIL import Image
import io

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'

# Create uploads folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Allowed extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def convert_bmp_to_lvgl_bin(bmp_file):
    """Convert BMP to LVGL binary format (RGB565)"""
    
    with open(bmp_file, 'rb') as f:
        # Read BMP header
        header = f.read(54)
        
        # Parse BMP header
        if header[0:2] != b'BM':
            return None, "Not a valid BMP file"
        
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
        
        # Seek to pixel data
        f.seek(data_offset)
        pixel_data = f.read()
        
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
                        
                        # Convert to RGB565 (16-bit) to match LV_COLOR_DEPTH 16
                        r5 = (r >> 3) & 0x1F  # 5 bits
                        g6 = (g >> 2) & 0x3F  # 6 bits
                        b5 = (b >> 3) & 0x1F  # 5 bits
                        rgb565 = (r5 << 11) | (g6 << 5) | b5
                        
                        # Swap bytes for LV_COLOR_16_SWAP = 1
                        rgb565_data.append((rgb565 >> 8) & 0xFF)  # High byte first
                        rgb565_data.append(rgb565 & 0xFF)         # Low byte
        else:
            return None, f"Unsupported BMP bit depth: {bpp}bpp"
        
        # Create LVGL binary format with header
        # LVGL img header: cf (4 bytes) + w (4 bytes) + h (4 bytes) + reserved (4 bytes)
        lvgl_header = struct.pack('<IIII', 
            4,      # LV_IMG_CF_TRUE_COLOR (RGB565) to match LV_COLOR_DEPTH 16
            width,
            height,
            0       # reserved
        )
        
        # Combine header and data
        output_data = bytearray(lvgl_header)
        output_data.extend(rgb565_data)
        
        return bytes(output_data), None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/convert', methods=['POST'])
def convert():
    """API endpoint to convert image to LVGL binary"""
    try:
        # Check if file is in request
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed. Allowed: ' + ', '.join(ALLOWED_EXTENSIONS)}), 400
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        upload_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(upload_path)
        
        # Crop and resize image to 320x480 using PIL (cover mode)
        try:
            img = Image.open(upload_path)
            
            # Calculate scaling to cover 320x480
            img_width, img_height = img.size
            scale = max(320 / img_width, 480 / img_height)
            
            # Resize image
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Crop to center 320x480
            left = (new_width - 320) // 2
            top = (new_height - 480) // 2
            img = img.crop((left, top, left + 320, top + 480))
            
            resized_path = os.path.join(app.config['UPLOAD_FOLDER'], 'resized_' + filename)
            img.save(resized_path)
        except Exception as e:
            os.remove(upload_path)
            return jsonify({'error': f'Failed to resize image: {str(e)}'}), 400
        
        # Convert to BMP
        bmp_path = os.path.join(app.config['UPLOAD_FOLDER'], 'temp.bmp')
        try:
            # Use PIL to convert to BMP
            img_bmp = Image.open(resized_path).convert('RGB')
            img_bmp.save(bmp_path)
        except Exception as e:
            os.remove(upload_path)
            os.remove(resized_path)
            return jsonify({'error': f'Failed to convert to BMP: {str(e)}'}), 400
        
        # Convert BMP to LVGL binary
        lvgl_data, error = convert_bmp_to_lvgl_bin(bmp_path)
        if error:
            os.remove(upload_path)
            os.remove(resized_path)
            os.remove(bmp_path)
            return jsonify({'error': error}), 400
        
        # Clean up temporary files
        os.remove(upload_path)
        os.remove(resized_path)
        os.remove(bmp_path)
        
        # Send binary file
        return send_file(
            io.BytesIO(lvgl_data),
            mimetype='application/octet-stream',
            as_attachment=True,
            download_name='image.bin'
        )
    
    except Exception as e:
        return jsonify({'error': f'Conversion failed: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
