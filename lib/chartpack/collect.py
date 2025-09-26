import os
import json
import shutil
import random
from PIL import Image
from tqdm import tqdm
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName, getRatingClassName, toValidFileName
from lib.chartpack.songlist.verif import isStandardBgs

def _obfuscateSonglist(songlist: dict, event_infos: dict) -> None:
	for song in songlist['songs']:
		songid = song['id']
		event_info = event_infos[songid]

		live_id = event_info['live_id']

		song['title_localized']['en'] = f'{AAFConfig.eventName} Chart {live_id}'

def collectChartpacks() -> bool:
	'''
	读取`data/event_infos.json`和`data/songlist.json`，根据其中的内容整合出每一场的开盒谱包，保存至`chartpacks`目录下。

	返回值
	- `bool`，是否成功处理完毕。
	'''

	all_succeeded = True

	data_path = os.path.join(AAFConfig.rootPath, 'data')
	collected_songs_path = os.path.join(AAFConfig.rootPath, 'collected', 'songs')
	collected_bg_path = os.path.join(AAFConfig.rootPath, 'collected', 'img', 'bg')
	chartpacks_path = os.path.join(AAFConfig.rootPath, 'chartpacks')

	event_infos_path = os.path.join(data_path, 'event_infos.json')
	songlist_path = os.path.join(data_path, 'songlist.json')

	try:
		with open(event_infos_path, 'r', encoding='utf-8') as f:
			event_infos = json.load(f)
	except Exception as e:
		logger.setContext(event_infos_path, getStepName()).error(f'读取文件时发生错误：{e}')
		return False

	try:
		with open(songlist_path, 'r', encoding='utf-8') as f:
			songlist = json.load(f)
	except Exception as e:
		logger.setContext(songlist_path, getStepName()).error(f'读取文件时发生错误：{e}')
		return False

	session_songlists = {}
	session_bgs = {}

	event_infos: dict
	full_songs: list = songlist['songs']

	for song in tqdm(full_songs, desc=getStepName()+'/collectInfo', leave=False):

		# 收集songlist信息
		songid = song['id']
		event_info = event_infos[songid]
		
		session = event_info['live_session']

		if session not in session_songlists:
			session_songlists[session] = []
		
		session_songlists[session].append(song)

		# 收集必要背景图
		required_bgs = []

		bg = song['bg']
		if not isStandardBgs(bg):
			required_bgs.append(bg)
		
		for diff in song['difficulties']:
			diff_bg = diff.get('bg')
			if diff_bg is not None and not isStandardBgs(diff_bg) and diff_bg not in required_bgs:
				required_bgs.append(diff_bg)
		
		if session not in session_bgs:
			session_bgs[session] = []
		
		session_bgs[session] += required_bgs

	sessions_list = list(session_songlists.items())
	for session, songs in tqdm(sessions_list, desc=getStepName()+'/distributeGroup', leave=False):

		# 准备文件夹结构
		chartpack_path = os.path.join(chartpacks_path, f'Chartpack {session + 1}')
		songs_path = os.path.join(chartpack_path, 'songs')
		bg_path = os.path.join(chartpack_path, 'img', 'bg')

		try:
			os.makedirs(songs_path)
		except Exception as e:
			logger.setContext(songs_path, getStepName()).error(f'创建路径时发生错误：{e}')
			all_succeeded = False
			continue
		
		try:
			os.makedirs(bg_path)
		except Exception as e:
			logger.setContext(bg_path, getStepName()).error(f'创建路径时发生错误：{e}')
			all_succeeded = False
			continue

		# 写入songlist
		merged_songlist = {'songs': songs}
		try:
			target_songlist_path = os.path.join(songs_path, 'songlist_original')
			with open(target_songlist_path, 'w', encoding='utf-8') as f:
				json.dump(merged_songlist, f, ensure_ascii=False, indent=4)
		except Exception as e:
			logger.setContext(target_songlist_path, getStepName()).error(f'写入文件时发生错误：{e}')
			all_succeeded = False
	
		_obfuscateSonglist(merged_songlist, event_infos)
		try:
			obfuscated_songlist_path = os.path.join(songs_path, 'songlist')
			with open(obfuscated_songlist_path, 'w', encoding='utf-8') as f:
				json.dump(merged_songlist, f, ensure_ascii=False, indent=4)
		except Exception as e:
			logger.setContext(obfuscated_songlist_path, getStepName()).error(f'写入文件时发生错误：{e}')
			all_succeeded = False
		
		# 复制歌曲文件夹
		for song in tqdm(songs, desc=getStepName()+'/distributeSongs', leave=False):
			songid = song['id']
			
			target_songs_path = os.path.join(songs_path, songid)
			original_songs_path = os.path.join(collected_songs_path, songid)
			try:
				shutil.copytree(original_songs_path, target_songs_path)
			except Exception as e:
				logger.setContext(target_songs_path, getStepName()).error(f'复制文件夹时发生错误：{e}')
				all_succeeded = False
				continue
			
		# 复制背景图
		bgs = session_bgs[session]
		for bg in tqdm(bgs, desc=getStepName()+'/distributeBgs', leave=False):
			target_bg_path = os.path.join(bg_path, f'{bg}.jpg')
			original_bg_path = os.path.join(collected_bg_path, f'{bg}.jpg')
			try:
				shutil.copy2(original_bg_path, target_bg_path)
			except Exception as e:
				logger.setContext(target_bg_path, getStepName()).error(f'复制文件时发生错误：{e}')
				all_succeeded = False
				continue

	return all_succeeded

def backupNormalCovers() -> bool:
	'''
	移动`chartpacks`目录下每个谱包的全部正常曲绘到谱包下的`covers_backup`文件夹。

	返回值
	- `bool`，是否成功处理完毕。
	'''
	all_succeeded = True

	chartpack_path = os.path.join(AAFConfig.rootPath, 'chartpacks')

	entries = list(os.scandir(chartpack_path))
	for entry in tqdm(entries, desc=getStepName()+'/packs', leave=False):
		if not entry.is_dir():
			continue

		songs_path = os.path.join(entry, 'songs')
		backup_path = os.path.join(entry, 'covers_backup')

		subentries = list(os.scandir(songs_path))
		for subentry in tqdm(subentries, desc=getStepName()+'/songs', leave=False):
			if not subentry.is_dir():
				continue
			
			songid = subentry.name
			covers_path = os.path.join(backup_path, songid)

			try:
				os.makedirs(covers_path)
			except Exception as e:
				logger.setContext(covers_path, getStepName()).error(f'创建文件夹时发生错误：{e}')
				all_succeeded = False
				continue
			
			try:
				for pic in ['base.jpg', 'base_256.jpg']:
					pic_src = os.path.join(subentry, pic)
					pic_dst = os.path.join(covers_path, pic)
					shutil.move(pic_src,pic_dst)
			except Exception as e:
				logger.setContext(pic_src, getStepName()).error(f'复制文件时发生错误：{e}')
				all_succeeded = False
				continue

	return all_succeeded

def assignFoolishCovers() -> bool:
	'''
	`遍历chartpacks`目录下的每个谱面文件夹，为其分配奇异搞笑开盒曲绘。

	返回值
	- `bool`，是否成功处理完毕。
	'''
	all_succeeded = True

	chartpack_path = os.path.join(AAFConfig.rootPath, 'chartpacks')
	fcovers_path = os.path.join(AAFConfig.rootPath, 'foolish_covers')

	exts = ['.jpg', '.jpeg', '.png']
	pics = []

	entries = list(os.scandir(fcovers_path))
	for entry in tqdm(entries, desc=getStepName()+'collectCovers', leave=False):
		if not entry.is_file() or all([not entry.name.lower().endswith(ext) for ext in exts]):
			continue

		pics.append(entry.name)
	
	entries = list(os.scandir(chartpack_path))
	for entry in tqdm(entries, desc=getStepName()+'/chartpacks', leave=False):
		if not entry.is_dir():
			continue
		
		assigned = {}

		songs_path = os.path.join(entry, 'songs')
		subentries = list(os.scandir(songs_path))
		songs_to_assign = []
		for subentry in tqdm(subentries, desc=getStepName()+'/forceAssign', leave=False):
			if not subentry.is_dir():
				continue

			songid = subentry.name
			pic_found = False
			for ext in exts:
				pic = songid + ext
				if pic in pics:
					pic_found = True
					break
			
			if pic_found:
				assigned[songid] = pic
				pics.remove(pic)
			else:
				songs_to_assign.append(songid)
		
		if songs_to_assign:
			song_count = len(songs_to_assign)
			pic_count = len(pics)
			
			base_assign = song_count // pic_count
			extra_assign = song_count % pic_count

			random.shuffle(pics)
			assignment_plan = []
			for idx, pic in enumerate(pics):
				count = base_assign + 1 if idx < extra_assign else base_assign
				assignment_plan.extend([pic] * count)
			
			random.shuffle(assignment_plan)
			for idx, songid in enumerate(songs_to_assign):
				assigned[songid] = assignment_plan[idx]
		
		for songid, pic in assigned.items():
			song_path = os.path.join(songs_path, songid)
			try:
				os.makedirs(song_path, exist_ok=True)
			except Exception as e:
				logger.setContext(song_path, getStepName()).error(f'创建文件夹时发生错误：{e}')
				all_succeeded = False
				continue


			pic_src = os.path.join(fcovers_path, pic)
			for pic_name, size in [
				('base.jpg', (512, 512)),
				('base_256.jpg', (256, 256))
			]:
				pic_dst = os.path.join(song_path, pic_name)
				try:
					with Image.open(pic_src) as img:
						resized_img = img.resize(size, Image.LANCZOS)
						resized_img.save(pic_dst)
				except Exception as e:
					logger.setContext(pic_dst, getStepName()).error(f'复制文件时发生错误：{e}')
					all_succeeded = False
					continue

	return all_succeeded

def compressChartpacks() -> bool:
	'''
	将`chartpacks`目录下的谱包文件夹压缩为zip压缩包。

	返回值
	- `bool`，是否成功处理完毕。
	'''
	all_succeeded = True

	chartpack_path = os.path.join(AAFConfig.rootPath, 'chartpacks')

	entries = list(os.scandir(chartpack_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_dir():
			continue

		try:
			shutil.make_archive(entry.path, 'zip', entry.path, '.')
		except Exception as e:
			logger.setContext(entry.path, getStepName()).error(f'压缩文件时发生错误：{e}')
			all_succeeded = False
			continue
		
		try:
			shutil.rmtree(entry.path)
		except Exception as e:
			logger.setContext(entry.path, getStepName()).error(f'删除文件夹时发生错误：{e}')
			all_succeeded = False
			continue
	
	return all_succeeded

def collectRenderedVideos() -> bool:
	'''
	遍历`collected`目录下的每个谱面文件夹，将其`Rendering`中的视频移动至`videos`文件夹。

	返回值
	- `bool`，是否成功处理完毕。
	'''
	all_succeeded = True

	collected_path = os.path.join(AAFConfig.rootPath, 'collected', 'songs')
	data_path = os.path.join(AAFConfig.rootPath, 'data')
	videos_path = os.path.join(AAFConfig.rootPath, 'videos')

	songlist_path = os.path.join(data_path, 'songlist.json')
	try:
		with open(songlist_path, 'r', encoding='utf-8') as f:
			songlist = json.load(f)
	except Exception as e:
		logger.setContext(songlist_path, getStepName()).error(f'打开文件时发生错误：{e}')
		return False
	
	event_infos_path = os.path.join(data_path, 'event_infos.json')
	try:
		with open(event_infos_path, 'r', encoding='utf-8') as f:
			event_infos = json.load(f)
	except Exception as e:
		logger.setContext(event_infos_path, getStepName()).error(f'打开文件时发生错误：{e}')
		return False
	
	video_titles = {}
	songs = songlist['songs']
	for song in tqdm(songs, desc=getStepName()+'generateVideoTitles', leave=False):
		songid = song['id']
		titles = {}
		for diff in song['difficulties']:
			rtclass = diff['ratingClass']
			rating = diff['rating']
			if rating == -1:
				continue

			title = diff.get('title_localized', song['title_localized'])['en']
			live_id = event_infos[songid]['live_id']
			video_title = toValidFileName(f'{live_id}|{title}|{getRatingClassName(rtclass)}.mp4')
			titles[rtclass] = video_title
		
		video_titles[songid] = titles

	renaming_list = []

	entries = list(os.scandir(collected_path))
	for entry in tqdm(entries, desc=getStepName()+'/collectVideosPaths', leave=False):
		if not entry.is_dir():
			continue

		songid = entry.name
		rendering_path = os.path.join(entry, 'Rendering')
		if not os.path.exists(rendering_path):
			logger.setContext(rendering_path, getStepName()).error(f'{songid} 未渲染谱面预览')
			all_succeeded = False
			continue
		
		videos = []
		for video in os.scandir(rendering_path):
			if not video.is_file() or not video.name.lower().endswith('.mp4'):
				continue
			
			videos.append(video)
		
		if not videos:
			logger.setContext(rendering_path, getStepName()).error(f'{songid} 未渲染谱面预览')
			all_succeeded = False
			continue

		titles = video_titles[songid]
		
		if len(titles) == 1 and len(videos) == 1:
			video_dst = os.path.join(videos_path, list(titles.values())[0])
			renaming_list.append((videos[0].path, video_dst))
		else:
			for video in videos:
				video_name = video.name[:-4]
				video_src = video.path
				try:
					rtclass = int(video_name)
					if rtclass not in AAFConfig.allowedRatingClass:
						raise ValueError()
					
				except ValueError:
					msg = f'无法将 \"{video_name}\" 识别为 ratingClass'
					logger.setContext(video_src, getStepName()).error(msg)
					all_succeeded = False
					continue
				
				title = titles.get(rtclass)
				if title is None:
					msg = f'songlist 中未启用 ratingClass {rtclass}，但找到了对应的谱面预览视频'
					logger.setContext(video_src, getStepName()).error(msg)
					all_succeeded = False
					continue

				del titles[rtclass]
				
				video_dst = os.path.join(videos_path, title)
				renaming_list.append((video_src, video_dst))
		
			if titles:
				for rtclass in titles:
					msg = f'songlist 中启用了 ratingClass {rtclass}，但未能找到对应的谱面预览视频'
					logger.setContext(rendering_path, getStepName()).error(msg)
					all_succeeded = False
					continue

	for video_src, video_dst in tqdm(renaming_list, desc=getStepName()+'/collectVideos', leave=False):
		try:
			shutil.move(video_src, video_dst)
		except Exception as e:
			msg = f'移动文件时发生错误：{e}'
			logger.setContext(video_src, getStepName()).error(msg)
			all_succeeded = False
			continue

	return all_succeeded
