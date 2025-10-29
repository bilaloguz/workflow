from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List
import os
import subprocess
import re
import json
from ..deps import require_admin

router = APIRouter(prefix="/fs", tags=["fs"], dependencies=[Depends(require_admin)])

@router.get("/dirs")
def list_dirs(path: str = Query("/")):
	try:
		# Normalize path
		norm = os.path.abspath(path)
		if not os.path.exists(norm):
			raise HTTPException(status_code=404, detail="Path not found")
		if not os.path.isdir(norm):
			raise HTTPException(status_code=400, detail="Path is not a directory")
		dirs: List[dict] = []
		with os.scandir(norm) as it:
			for entry in it:
				if entry.is_dir(follow_symlinks=False):
					dirs.append({"name": entry.name, "path": os.path.join(norm, entry.name)})
		dirs.sort(key=lambda d: d["name"].lower())
		parent = os.path.dirname(norm) if norm != os.path.dirname(norm) else None
		return {"path": norm, "parent": parent, "dirs": dirs}
	except HTTPException:
		raise
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

@router.get("/ffmpeg/formats")
def get_ffmpeg_formats():
	try:
		result = subprocess.run(['ffmpeg', '-formats'], capture_output=True, text=True, timeout=10)
		if result.returncode != 0:
			raise HTTPException(status_code=500, detail="ffmpeg command failed")
		
		formats = []
		for line in result.stdout.split('\n'):
			# Parse lines like " D  mp4             MP4 (MPEG-4 Part 14)"
			match = re.match(r'^\s*[DE]\s+(\w+)\s+(.+)$', line)
			if match:
				format_code = match.group(1).strip()
				description = match.group(2).strip()
				formats.append({"code": format_code, "description": description})
		
		# Sort by format code
		formats.sort(key=lambda x: x["code"])
		return {"formats": formats}
	except subprocess.TimeoutExpired:
		raise HTTPException(status_code=500, detail="ffmpeg command timed out")
	except FileNotFoundError:
		raise HTTPException(status_code=500, detail="ffmpeg not found")
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

@router.get("/ffmpeg/audio-codecs")
def get_ffmpeg_audio_codecs():
	try:
		result = subprocess.run(['ffmpeg', '-codecs'], capture_output=True, text=True, timeout=10)
		if result.returncode != 0:
			raise HTTPException(status_code=500, detail="ffmpeg command failed")
		
		codecs = []
		for line in result.stdout.split('\n'):
			# Parse lines like " D.VI.S 012v                 Uncompressed 4:2:2 10-bit"
			# Look for lines with "A" (Audio) in the flags
			if 'A' in line[:10] and not line.startswith('Codecs:'):
				parts = line.strip().split()
				if len(parts) >= 3:
					flags = parts[0]
					codec_code = parts[1]
					description = ' '.join(parts[2:])
					# Only include audio codecs (A in flags)
					if 'A' in flags:
						codecs.append({"code": codec_code, "description": description})
		
		# Sort by codec code
		codecs.sort(key=lambda x: x["code"])
		return {"codecs": codecs}
	except subprocess.TimeoutExpired:
		raise HTTPException(status_code=500, detail="ffmpeg command timed out")
	except FileNotFoundError:
		raise HTTPException(status_code=500, detail="ffmpeg not found")
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

@router.get("/ffmpeg/video-codecs")
def get_ffmpeg_video_codecs():
	try:
		result = subprocess.run(['ffmpeg', '-codecs'], capture_output=True, text=True, timeout=10)
		if result.returncode != 0:
			raise HTTPException(status_code=500, detail="ffmpeg command failed")
		
		codecs = []
		for line in result.stdout.split('\n'):
			# Parse lines like " D.VI.S 012v                 Uncompressed 4:2:2 10-bit"
			# Look for lines with "V" (Video) in the flags
			if 'V' in line[:10] and not line.startswith('Codecs:'):
				parts = line.strip().split()
				if len(parts) >= 3:
					flags = parts[0]
					codec_code = parts[1]
					description = ' '.join(parts[2:])
					# Only include video codecs (V in flags)
					if 'V' in flags:
						codecs.append({"code": codec_code, "description": description})
		
		# Sort by codec code
		codecs.sort(key=lambda x: x["code"])
		return {"codecs": codecs}
	except subprocess.TimeoutExpired:
		raise HTTPException(status_code=500, detail="ffmpeg command timed out")
	except FileNotFoundError:
		raise HTTPException(status_code=500, detail="ffmpeg not found")
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

from pydantic import BaseModel

class MediaInfoRequest(BaseModel):
	file_path: str
	output_format: str = "json"
	metadata_fields: list[str] = ["format", "duration", "fileSize", "videoCodec", "width", "height", "frameRate", "audioCodec", "audioChannels", "audioSampleRate"]
	verbose: bool = False
	include_technical: bool = True
	include_tags: bool = True
	include_cover_art: bool = True

@router.post("/mediainfo")
def get_mediainfo(request: MediaInfoRequest):
	file_path = request.file_path
	output_format = request.output_format
	metadata_fields = request.metadata_fields
	verbose = request.verbose
	include_technical = request.include_technical
	include_tags = request.include_tags
	include_cover_art = request.include_cover_art
	try:
		# Validate file path
		if not os.path.exists(file_path):
			raise HTTPException(status_code=404, detail="File not found")
		if not os.path.isfile(file_path):
			raise HTTPException(status_code=400, detail="Path is not a file")
		
		# Build mediainfo command
		cmd = ['mediainfo']
		
		# Add format flag
		if output_format == "json":
			cmd.extend(['--Output=JSON'])
		elif output_format == "xml":
			cmd.extend(['--Output=XML'])
		elif output_format == "text":
			cmd.extend(['--Output=TEXT'])
		elif output_format == "csv":
			cmd.extend(['--Output=CSV'])
		else:
			output_format = "json"
			cmd.extend(['--Output=JSON'])
		
		# Add verbosity
		if verbose:
			cmd.extend(['--Full'])
		
		# Add file path
		cmd.append(file_path)
		
		# Run mediainfo command
		result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
		
		if result.returncode != 0:
			raise HTTPException(status_code=500, detail=f"mediainfo command failed: {result.stderr}")
		
		# Process output based on format
		if output_format == "json":
			try:
				# Parse JSON and filter based on options
				data = json.loads(result.stdout)
				
				# Filter sections based on include_technical flag
				if not include_technical:
					if 'media' in data and 'track' in data['media']:
						# Remove technical tracks, keep only general info
						data['media']['track'] = [t for t in data['media']['track'] if t.get('@type') == 'General']
				
				# Filter tags if not requested
				if not include_tags:
					# Remove tag-related fields from tracks
					if 'media' in data and 'track' in data['media']:
						for track in data['media']['track']:
							# Remove tag fields (they usually start with 'tag_')
							track = {k: v for k, v in track.items() if not k.startswith('tag_')}
				
				# Remove cover art data if not requested
				if not include_cover_art:
					# Remove cover art related fields
					if 'media' in data and 'track' in data['media']:
						for track in data['media']['track']:
							# Remove cover art fields
							track = {k: v for k, v in track.items() if not k.lower().startswith(('cover', 'artwork'))}
				
				return {
					"format": output_format,
					"data": data,
					"raw_output": result.stdout if verbose else None
				}
			except json.JSONDecodeError:
				raise HTTPException(status_code=500, detail="Failed to parse mediainfo JSON output")
		else:
			# For non-JSON formats, return the raw output
			return {
				"format": output_format,
				"data": result.stdout,
				"raw_output": result.stdout if verbose else None
			}
			
	except subprocess.TimeoutExpired:
		raise HTTPException(status_code=500, detail="mediainfo command timed out")
	except FileNotFoundError:
		raise HTTPException(status_code=500, detail="mediainfo not found. Please install MediaInfo CLI tool.")
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))
