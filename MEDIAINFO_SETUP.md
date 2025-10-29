# MediaInfo Service Setup

## Overview
The MediaInfo service extracts comprehensive metadata from video, audio, and image files using the MediaInfo CLI tool.

## Installation

### Ubuntu/Debian
```bash
sudo apt update
sudo apt install mediainfo
```

### CentOS/RHEL/Fedora
```bash
# CentOS/RHEL
sudo yum install mediainfo

# Fedora
sudo dnf install mediainfo
```

### macOS
```bash
brew install mediainfo
```

### Windows
Download from: https://mediaarea.net/en/MediaInfo/Download/Windows

## Verification
Test if MediaInfo is installed correctly:
```bash
mediainfo --version
```

## Features

### Input Options
- **Input Path**: Path to the media file to analyze
- **Output Format**: Choose from JSON, XML, Text, or CSV
- **Include Technical Details**: Include codec, bitrate, resolution info
- **Include Tags**: Include metadata tags (artist, title, etc.)
- **Include Cover Art**: Extract embedded cover art data
- **Verbose Output**: Full detailed output

### Output Formats
- **JSON**: Structured data for programmatic use
- **XML**: MediaInfo's native format
- **Text**: Human-readable format
- **CSV**: Spreadsheet-compatible format

### Use Cases
- Video file analysis for workflow automation
- Audio file metadata extraction
- Image file information gathering
- Quality control and validation
- Content management systems

## API Endpoint
```
POST /fs/mediainfo
```

### Request Body
```json
{
  "file_path": "/path/to/video.mp4",
  "output_format": "json",
  "include_technical": true,
  "include_tags": true,
  "include_cover_art": false,
  "verbose": false
}
```

### Response
```json
{
  "format": "json",
  "data": {
    "media": {
      "track": [
        {
          "@type": "General",
          "Format": "MPEG-4",
          "Duration": "00:01:30.000",
          "FileSize": "15000000"
        },
        {
          "@type": "Video",
          "Format": "AVC",
          "Width": "1920",
          "Height": "1080",
          "FrameRate": "30.000"
        }
      ]
    }
  }
}
```

## Integration
The MediaInfo service integrates seamlessly with the workflow builder:
1. Drag the MediaInfo service to your workflow canvas
2. Configure input path and output options
3. Connect to other services for automated processing
4. Use extracted metadata for decision-making in workflows

## Troubleshooting

### Common Issues
1. **"mediainfo not found"**: Install MediaInfo CLI tool
2. **Permission denied**: Check file permissions and paths
3. **Timeout errors**: Large files may take longer to process
4. **JSON parsing errors**: Ensure output format is set correctly

### Performance Tips
- Use JSON format for programmatic processing
- Disable verbose output unless needed
- Process files in smaller batches for large workflows
- Consider caching results for repeated analysis
