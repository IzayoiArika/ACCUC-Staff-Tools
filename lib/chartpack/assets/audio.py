import os
import json
import shutil
from tqdm import tqdm
from pydub import AudioSegment
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName
from lib.chartpack.assets.aff.objects import *

def _sec2time(sec: int | float) -> str:
	return f'{int(sec/60)}:{int(sec)%60}'

def checkAndCopyMusic() -> bool:
	'''
	遍历`unzipped`全部子文件夹，根据`songlist`查找所有必需的音源，另存到`collected`同名子文件夹。

	返回值
	- `bool`，是否所有`songlist`均处理完毕。
	'''
	all_succeeded = True

	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')
	collected_path = os.path.join(AAFConfig.rootPath, 'collected', 'songs')

	entries = list(os.scandir(unzipped_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_dir():
			continue
		
		songid = entry.name

		try:
			songlist_path = os.path.join(entry, 'songlist')
			with open(songlist_path, 'r', encoding='utf-8') as f:
				songlist = json.load(f)
		except Exception as e:
			logger.setContext(entry.path, getStepName()).error(f'读取文件时发生错误：{e}')
			all_succeeded = False
			continue
		
		audio_diffs = ['base']
		for diff in songlist['difficulties']:
			if diff.get('audioOverride', False):
				rtclass = diff['ratingClass']
				audio_diffs.append(rtclass)
		
		for audio_diff in audio_diffs:
			audio_name = f'{audio_diff}.ogg'
			audio_path = os.path.join(entry, audio_name)
			if not os.path.exists(audio_path):
				continue
			
			try:
				audio = AudioSegment.from_ogg(audio_path)
				duration_ms = len(audio)
				duration = duration_ms / 1000

				if duration < AAFConfig.audioMinLength or duration > AAFConfig.audioMaxLength:
					duration_str = f'音频长度（{_sec2time(duration)}）超出允许的范围（{_sec2time(AAFConfig.audioMinLength)} ~ {_sec2time(AAFConfig.audioMaxLength)}）'
					logger.setContext(audio_path, getStepName()).error(duration_str)
					all_succeeded = False
					continue
				
				target_audio_path = os.path.join(collected_path, songid, audio_name)
				shutil.copy2(audio_path, target_audio_path)
			except Exception as e:
				logger.setContext(audio_path, getStepName()).error(f'打开音频时发生错误：{e}')
				all_succeeded = False
				continue

	return all_succeeded

def cutPreviewsClips() -> bool:
	'''
	遍历`collected`全部子文件夹，根据`songlist`的`audioPreview(End)`字段，将音源裁剪为对应的预览音频，另存到同目录下。

	返回值
	- `bool`，是否所有`songlist`均处理完毕。

	相关配置项
	- `audioFadeInLengthMs`
	- `audioFadeOutLengthMs`
	- `audioFadeInLengthMinMs`
	- `audioFadeOutLengthMinMs`
		- 控制淡入淡出的（最短）时长。
	'''
	all_succeeded = True

	collected_path = os.path.join(AAFConfig.rootPath, 'collected', 'songs')

	entries = list(os.scandir(collected_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_dir():
			continue
		
		songid = entry.name

		try:
			songlist_path = os.path.join(entry, 'songlist')
			with open(songlist_path, 'r', encoding='utf-8') as f:
				songlist = json.load(f)
		
		except Exception as e:
			logger.setContext(entry.path, getStepName()).error(f'读取文件时发生错误：{e}')
			all_succeeded = False
			continue
		
		for subentry in os.scandir(entry.path):
			if not subentry.is_file() or not subentry.name.lower().endswith('.ogg'):
				continue
			
			subpath = subentry.path
			basename, _ = os.path.splitext(subentry.name)
			audio_begin, audio_end = None, None

			if basename == 'base':
				preview_name = 'preview.ogg'
				audio_begin = songlist['audioPreview']
				audio_end = songlist['audioPreviewEnd']
			else:
				preview_name = f'{basename}_preview.ogg'
				for diff in songlist['difficulties']:
					if diff['ratingClass'] == basename:
						audio_begin = diff['audioPreview']
						audio_end = diff['audioEnd']
						break
			
			if audio_begin is None or audio_end is None:
				logger.setContext(subpath, getStepName()).error(f'无法读取 songlist.audioPreview(End)')
				all_succeeded = False
				continue

			try:
				audio: AudioSegment = AudioSegment.from_ogg(subpath)
			except Exception as e:
				logger.setContext(subpath, getStepName()).error(f'打开音频时发生错误：{e}')
				all_succeeded = False
				continue

			duration_ms = len(audio)

			fade_in_ms = AAFConfig.audioFadeInLengthMs
			fade_out_ms = AAFConfig.audioFadeOutLengthMs

			if audio_begin - fade_in_ms < 0:
				audio_begin = 0
				fade_in_ms = max(audio_begin, AAFConfig.audioFadeInLengthMinMs)
			
			if audio_end + fade_out_ms > duration_ms:
				audio_end = duration_ms
				fade_out_ms = max(duration_ms - audio_end, AAFConfig.audioFadeOutLengthMinMs)

			preview_path = os.path.join(collected_path, songid, preview_name)
			preview_clip = audio[audio_begin:audio_end].fade_in(fade_in_ms).fade_out(fade_out_ms)

			try:
				preview_clip.export(preview_path, format='ogg')
			except Exception as e:
				logger.setContext(preview_path, getStepName()).error(f'保存音频时发生错误：{e}')
				all_succeeded = False
				continue

	return all_succeeded

def checkAndCopyHitsound() -> bool:
	'''
	遍历`collected/songs`全部子文件夹，根据AFF文件查找所有必需的特殊音频，然后从`unzipped`复制到`collected/songs`的同名子文件夹。

	返回值
	- `bool`，是否所有`songlist`均处理完毕。
	'''
	all_succeeded = True

	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')
	collected_path = os.path.join(AAFConfig.rootPath, 'collected', 'songs')

	entries = list(os.scandir(collected_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_dir():
			continue
		
		songid = entry.name
		for subentry in os.scandir(entry):
			if not subentry.is_file() or not subentry.name.lower().endswith('.aff'):
				continue

			aff = Aff.load(subentry.path)
			if aff is None:
				all_succeeded = False
				continue
			
			hitsounds = []
			for group in aff.groups:
				for event in group.events:
					if type(event) not in (Arc, ScaledArctap):
						continue

					hitsound = event.hitsound
					if hitsound is not None and hitsound not in hitsounds:
						hitsounds.append(hitsound)
			
			for hitsound in hitsounds:
				unzipped_song_path = os.path.join(unzipped_path, songid)
				hitsound_path = os.path.join(unzipped_song_path, hitsound)
				if not os.path.exists(hitsound_path):
					logger.setContext(unzipped_song_path, getStepName()).error(f'缺少特殊音频：{hitsound}')
					all_succeeded = False
					continue

				target_path = os.path.join(collected_path, songid, hitsound)
				shutil.copy2(hitsound_path, target_path)

	return all_succeeded
