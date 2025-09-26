import os
import json
from tqdm import tqdm
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName, clearLineAndMoveUp
from lib.chartpack.songlist.utils import isValidSongID

_CLEAN_SONGLIST = {
	'id': '',
	'title_localized': {

	},
	'artist': '',
	'bpm': '',
	'bpm_base': 0,
	'set': 'base',
	'purchase': '',
	'date': AAFConfig.songlistDate,
	'version': AAFConfig.songlistVersion,
	'side': 0,
	'bg': '',
	'audioPreview': 0,
	'audioPreviewEnd': 0,
	'difficulties': [

	]
}
_CLEAN_SONGLIST_CONFIRMED_FIELDS = [
	'set', 'purchase', 'date', 'version'
]
_DIFF_TEMPLATE = {
	'ratingClass': 0,
	'chartDesigner': '',
	'jacketDesigner': '',
	'rating': 0,
	'ratingPlus': False,
	'title_localized': None,
	'artist': None,
	'bpm': None,
	'bpm_base': None,
	'jacketOverride': None,
	'audioOverride': None,
}

def promptIdUpdate() -> bool:
	'''
	遍历其`unzipped`全部子文件夹，向用户询问如何更改`id`。

	返回值
	- `bool`，是否所有`songlist`均处理完毕。

	备注
	- 此函数在询问`id`如何更改后，**不会修改`songlist`，只会修改文件夹名。** 修改`songlist`的工作由下一步完成。
	'''
	all_succeeded = True

	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')

	confirmed = []
	to_modify = []

	entries = list(os.scandir(unzipped_path))
	for entry in tqdm(entries, desc=getStepName()+'/find', leave=False):
		if not entry.is_dir():
			continue
		
		basename = entry.name
		songlist_path = os.path.join(entry, 'songlist')
		try:
			with open(songlist_path, 'r', encoding='utf-8') as f:
				songlist = json.load(f)
		except Exception as e:
			logger.setContext(entry.path, getStepName()).error(f'读取文件时发生错误：{e}')
			all_succeeded = False
			continue
		
		to_modify.append((basename, dict(songlist)))
	
	cnt = len(to_modify)
	for idx, (basename, songlist) in enumerate(to_modify):
		while True:
			lines = [
				f'',
				f'进度：{int(idx  / cnt * 100 + 0.5)}% | {idx}/{cnt}',
				'-' * 30,
				f'{songlist["title_localized"]["en"]} - {songlist["artist"]}',
				f'ID: {songlist["id"]} | 文件夹名：{basename}',
				f'谱师：{" + ".join(songlist["event_info"]["charters"])}',
				'-' * 30,
			]
			print('\n'.join(lines))
			
			new_id = input('新ID（留空则使用文件夹名）：')
			if not new_id:
				new_id = basename
			
			for _ in range(len(lines) + 1):
				clearLineAndMoveUp()

			if isValidSongID(new_id) and new_id not in confirmed:
				confirmed.append(new_id)
				break
		
		entry_path = os.path.join(unzipped_path, basename)
		new_path = os.path.join(unzipped_path, new_id)
		os.rename(entry_path, new_path)
		# 这里我们不修改songlist，交给下一步处理。

	return all_succeeded

def createSongsFolders() -> bool:
	'''
	遍历`unzipped`全部子文件夹，并在`collected`目录下创建同名文件夹。

	返回值
	- `bool`，是否所有文件夹均创建成功。
	'''
	all_succeeded = True
	
	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')
	collected_path = os.path.join(AAFConfig.rootPath, 'collected', 'songs')

	entries = list(os.scandir(unzipped_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_dir():
			continue
			
		basename = entry.name
		target_path = os.path.join(collected_path, basename)
		try:
			os.makedirs(target_path)
		except OSError as e:
			logger.setContext(entry.path, getStepName()).error(f'创建目录时发生错误：{e}')
			all_succeeded = False
			continue

	return all_succeeded

def normalizeSonglists() -> bool:
	'''
	遍历`unzipped`全部子文件夹，将其`songlist`的`id`改为当前文件夹名，统一格式和字段后，另存至`collected`目录的同名文件夹下。

	同时，从`songlist`读取`event_info`，整合至`data/event_infos.json`。

	然后，将所有散装`songlist`整合至`data/songlist.json`。

	返回值
	- `bool`，是否所有`songlist`均处理完毕。

	相关配置项
	- `onlyDoStdSonglistCheck`：启用时不处理`event_info`相关逻辑。
	'''
	all_succeeded = True

	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')
	collected_path = os.path.join(AAFConfig.rootPath, 'collected', 'songs')
	data_path = os.path.join(AAFConfig.rootPath, 'data')

	event_infos = {}
	songs = []

	entries = list(os.scandir(unzipped_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_dir():
			continue
		
		songid = entry.name
		songlist_path = os.path.join(entry, 'songlist')
		try:
			with open(songlist_path, 'r', encoding='utf-8') as f:
				songlist = json.load(f)
		except json.JSONDecodeError as e:
			logger.setContext(entry.path, getStepName()).error(f'读取文件时发生错误：{e}')
			all_succeeded = False
			continue
		
		try:
			new_songlist = dict(_CLEAN_SONGLIST)
			for key in new_songlist:
				if key in _CLEAN_SONGLIST_CONFIRMED_FIELDS:
					continue
				new_songlist[key] = songlist[key]

			if not AAFConfig.onlyDoStdSonglistCheck:
				event_info = songlist['event_info']
				event_infos[songid] = event_info
			
			diffs = songlist['difficulties']
			new_diffs = []
			to_remove = []
			for diff in diffs:
				new_diff = dict(_DIFF_TEMPLATE)
				for key in new_diff:
					if key in diff:
						new_diff[key] = diff[key]
						
				for key in new_diff:
					if key not in ['chartDesigner', 'jacketDesigner', 'rating', 'ratingClass']:
						if not new_diff[key]:
							to_remove.append(key)

				for key in to_remove:
					if key in new_diff:
						del new_diff[key]

				new_diffs.append(new_diff)

			new_diffs.sort(key=lambda x: x['ratingClass'])
			new_songlist['difficulties'] = new_diffs

			new_songlist['id'] = songid
		except KeyError as e:
			logger.setContext(songlist_path, getStepName()).error(f'处理文件时发生错误：{e}')
			all_succeeded = False
			continue
		
		try:
			songlist_path = os.path.join(collected_path, songid, 'songlist')
			with open(songlist_path, 'w', encoding='utf-8') as f:
				json.dump(new_songlist, f, ensure_ascii=False, indent=4)
		except Exception as e:
			logger.setContext(songlist_path, getStepName()).error(f'写入文件时发生错误：{e}')
			all_succeeded = False
			continue

		songs.append(new_songlist)
	
	if not AAFConfig.onlyDoStdSonglistCheck:
		try:
			event_infos_path = os.path.join(data_path, 'event_infos.json')
			with open(event_infos_path, 'w', encoding='utf-8') as f:
				json.dump(event_infos, f, ensure_ascii=False, indent=4)
		except Exception as e:
			logger.setContext(event_infos_path, getStepName()).error(f'写入文件时发生错误：{e}')
			all_succeeded = False
	
	try:
		full_songlist_path = os.path.join(data_path, 'songlist.json')
		with open(full_songlist_path, 'w', encoding='utf-8') as f:
			json.dump({'songs': songs}, f, ensure_ascii=False, indent=4)
	except Exception as e:
		logger.setContext(full_songlist_path, getStepName()).error(f'写入文件时发生错误：{e}')
		all_succeeded = False
	
	return all_succeeded