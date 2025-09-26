import os
import json
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import *

def asciifyTitlesAndArtists() -> bool:
	'''
	读取`data/songlist.json`，针对其中的每个非ASCII标题和曲师名，向用户请求人工转写。统一处理后，保存至`data/ascii.json`。

	返回值
	- `bool`，是否成功处理完毕。
	'''

	data_path = os.path.join(AAFConfig.rootPath, 'data')
	songlist_path = os.path.join(data_path, 'songlist.json')
	ascii_path = os.path.join(data_path, 'ascii.json')
	
	try:
		with open(songlist_path, 'r', encoding='utf-8') as f:
			songlist = json.load(f)
	except Exception as e:
		logger.setContext(songlist_path, getStepName()).error(f'读取文件时发生错误：{e}')
		return False
	
	ascii_names = {}
	songs = songlist['songs']
	cnt_doubled = len(songs) * 2
	i = 0
	for song in songs:
		songid = song['id']
		title = song['title_localized']['en']
		artist = song['artist']

		new_title = title
		while True:
			if new_title != '' and isAllAscii(new_title):
				break

			lines = [
				f'',
				f'进度：{int(i  / cnt_doubled * 100 + 0.5)}% | {i}/{cnt_doubled}',
				'-' * 30,
				f'原曲名：{title}',
			]
			print('\n'.join(lines))
			
			new_title = input('ASCII化曲名：').strip()
			for _ in range(len(lines) + 1):
				clearLineAndMoveUp()
		i += 1
		
		new_artist = artist
		while True:
			if new_artist != '' and isAllAscii(new_artist):
				break

			lines = [
				f'',
				f'进度：{int(i  / cnt_doubled * 100 + 0.5)}% | {i}/{cnt_doubled}',
				'-' * 30,
				f'曲师：{artist}',
			]
			print('\n'.join(lines))
			
			new_artist = input('ASCII化曲师：').strip()
			for _ in range(len(lines) + 1):
				clearLineAndMoveUp()
		i += 1

		ascii_names[songid] = {
			'title': new_title,
			'artist': new_artist
		}
		
	try:
		with open(ascii_path, 'w', encoding='utf-8') as f:
			json.dump(ascii_names, f, ensure_ascii=False, indent=4)
	except Exception as e:
		logger.setContext(ascii_path, getStepName()).error(f'写入文件时发生错误：{e}')
		return False

	return True

def prepareGuessLetterDict() -> bool:
	'''
	读取`data/ascii.json`，将标题和曲名分组后，保存至`data/guessletter.json`。

	返回值
	- `bool`，是否成功处理完毕。
	'''
	data_path = os.path.join(AAFConfig.rootPath, 'data')
	ascii_path = os.path.join(data_path, 'ascii.json')
	guessletter_path = os.path.join(data_path, 'guessletter.json')
	
	try:
		with open(ascii_path, 'r', encoding='utf-8') as f:
			ascii_names = json.load(f)
	except Exception as e:
		logger.setContext(ascii_path, getStepName()).error(f'读取文件时发生错误：{e}')
		return False
	
	titles = []
	artists = []

	for ascii_name in ascii_names.values():
		titles.append(ascii_name['title'])
		artists.append(ascii_name['artist'])
	
	base_size = AAFConfig.baseSizePerGuessLetterGroup
	title_groups = randomSplitArray(titles, base_size)
	artist_groups = randomSplitArray(artists, base_size)

	gl_dicts = {
		f'artist_{i}': artist_group for i, artist_group in enumerate(artist_groups)
	} | {
		f'title_{i}': title_group for i, title_group in enumerate(title_groups)
	}
	
	try:
		with open(guessletter_path, 'w', encoding='utf-8') as f:
			json.dump(gl_dicts, f, ensure_ascii=False, indent=4)
	except Exception as e:
		logger.setContext(guessletter_path, getStepName()).error(f'写入文件时发生错误：{e}')
		return False

	return True