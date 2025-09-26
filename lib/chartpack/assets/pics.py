import os
import json
from PIL import Image
from tqdm import tqdm
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName
from lib.chartpack.songlist.verif import isStandardBgs

def checkAndResizeCovers() -> bool:
	'''
	遍历`unzipped`全部子文件夹，根据`songlist`查找所有必需的曲绘，然后选取分辨率最高的进行缩放，另存到`collected`同名子文件夹。

	返回值
	- `bool`，是否所有文件夹均处理完毕。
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
		
		cover_diffs = ['base']
		for diff in songlist['difficulties']:
			if diff.get('jacketOverride', False):
				rtclass = diff['ratingClass']
				cover_diffs.append(rtclass)
		
		for cover_diff in cover_diffs:
			cover_avails = [
				f'{cover_diff}.jpg',
				f'{cover_diff}_256.jpg',
				f'1080_{cover_diff}.jpg',
				f'1080_{cover_diff}_256.jpg',
			]
			best_cover_path = None
			best_cover_pix = 0

			for cover_avail in cover_avails:
				cover_path = os.path.join(entry, cover_avail)
				if not os.path.exists(cover_path):
					continue
				
				try:
					with Image.open(cover_path) as img:

						(w, h) = img.size
						area = h * w
						if area > best_cover_pix:
							best_cover_pix = area
							best_cover_path = cover_path
				except Exception as e:
					logger.setContext(cover_path, getStepName()).error(f'打开图片时发生错误：{e}')
					all_succeeded = False
					continue

			if best_cover_path is None:
				logger.setContext(entry.path, getStepName()).error(f'缺失 {cover_diff}.jpg')
				all_succeeded = False
				continue
			
			try:
				with Image.open(best_cover_path) as img:
					target_covers = [
						(f'{cover_diff}.jpg', (512, 512)),
						(f'{cover_diff}_256.jpg', (256, 256)),
					]
					target_path = os.path.join(collected_path, songid)
					for (target_cover, size) in target_covers:
						target_cover_path = os.path.join(target_path, target_cover)
						resized_img = img.resize(size, Image.LANCZOS)

						if img.mode == 'RGBA':
							background = Image.new('RGB', size, (255, 255, 255))
							background.paste(img, mask=img.split()[3])
							resized_img = background
						else:
							resized_img = resized_img.convert('RGB')

						resized_img.save(target_cover_path, 'JPEG')
			except Exception as e:
				logger.setContext(entry.path, getStepName()).error(f'处理或保存图片时发生错误：{e}')
				all_succeeded = False
				continue

	return all_succeeded

def checkAndResizeBgs() -> bool:
	'''
	遍历其`unzipped`全部子文件夹，根据`songlist`查找所有必需的非官方背景图，然后进行缩放，另存到`collected/img/bg`。

	返回值
	- `bool`，是否所有文件夹均处理完毕。
	'''
	all_succeeded = True

	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')
	collected_path = os.path.join(AAFConfig.rootPath, 'collected', 'img', 'bg')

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
		
		bgs = []
		global_bg = songlist['bg']
		if not isStandardBgs(global_bg):
			bgs.append(global_bg)
		
		for diff in songlist['difficulties']:
			diff_bg = diff.get('bg')
			if diff_bg is None or isStandardBgs(diff_bg):
				continue
			bgs.append(diff_bg)
		
		for bg in bgs:
			bg_name = f'{bg}.jpg'
			bg_path = os.path.join(entry, bg_name)
			if not os.path.exists(bg_path):
				logger.setContext(bg_path, getStepName()).error(f'未能找到自定义背景图 {bg_name}')
				all_succeeded = False
				continue

			try:
				with Image.open(bg_path) as img:
					target_bg_path = os.path.join(collected_path, bg_name)
					if os.path.exists(target_bg_path):
						logger.setContext(entry.path, getStepName()).error(f'存在重名的背景图：{bg_name}')
						all_succeeded = False
						continue
					
					size = (1280, 960) # 未来扩展为1080 bg时，这里改成(1920, 1440)
					resized_img = img.resize(size, Image.LANCZOS)

					if resized_img.mode == 'RGBA':
						background = Image.new('RGB', size, (255, 255, 255))
						background.paste(img, mask=img.split()[3])
						resized_img = background
					else:
						resized_img = resized_img.convert('RGB')
					
					resized_img.save(target_bg_path, 'JPEG')
			except Exception as e:
				logger.setContext(entry.path, getStepName()).error(f'处理或保存图片时发生错误：{e}')
				all_succeeded = False
				continue

	return all_succeeded