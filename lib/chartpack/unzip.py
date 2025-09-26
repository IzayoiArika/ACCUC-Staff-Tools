import os
import json
from tqdm import tqdm
from typing import IO
from random import randint
from zipfile import ZipFile, BadZipFile
from contextlib import nullcontext
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName

def _isValidSonglistFn(basename: str, ext: str) -> bool:
	'''
	检查文件名是否为合法的songlist文件名。

	参数
	- `basename`: `str`，文件名（不含后缀名）。
	- `ext`: `str`，文件后缀名。
	
	相关配置项
	- `strictSonglistMatch`: 严格匹配开关。启用时，文件名必须为`songlist`；否则可以为`songlist`+文件后缀名。
	- `allowedSonglistExts`: 仅启用严格匹配时生效。包含所有可被识别为`songlist`的文件后缀名。
	'''
	if basename != 'songlist':
		return False
	
	if AAFConfig.strictSonglistMatch:
		return ext == ''
	else:
		return ext in AAFConfig.allowedSonglistExts

def _isValidCoverFn(fnwoext: str) -> bool:
	'''
	检查文件名是否为合法的曲绘文件名。

	参数
	- `fnwoext`: `str`，文件名（不含后缀名）。
	
	相关配置项
	- `allowedRatingClass`: 包含所有可被识别为`ratingClass`的`int`数值，用于检查启用`jacketOverride`时的曲绘。
	'''
	# fnwoext for "file name without extension"
	if fnwoext.startswith('1080_'):
		fnwoext = fnwoext[5:]
	if fnwoext.endswith('_256'):
		fnwoext = fnwoext[:-4]
	
	try:
		ratingClass = int(fnwoext)
		return ratingClass in AAFConfig.allowedRatingClass
	except ValueError:
		return fnwoext == 'base'

_componentNames = {
	'aff': '谱面文件',
	'ogg': '歌曲音源',
	'cover': '曲绘图片',
	'songlist': 'songlist',
}

def _findMissingComponents(namelist: list[str]) -> str:
	'''
	从给定的文件名列表中，查找谱面压缩包缺少的组成部分。

	参数
	- `namelist`: `list[str]`，文件名列表。

	返回值
	- `str`，以顿号`、`连接的全部缺失组成部分。
	
	相关配置项
	- `allowedRatingClass`: 包含所有可被识别为`ratingClass`的`int`数值，用于检查AFF文件和启用`audioOverride`时的音源。
	'''
	# AFF, OGG, Cover, songlist
	component_exists = {
		'aff': False,
		'ogg': False,
		'cover': False,
		'songlist': False
	}
	for name in namelist:
		lower_name = name.lower()
		basename, ext = os.path.splitext(lower_name)

		if not component_exists['aff'] and ext == '.aff':
			try:
				if int(basename) in AAFConfig.allowedRatingClass:
					component_exists['aff'] = True
			except ValueError:
				pass
					
		elif not component_exists['ogg'] and ext == '.ogg':
			try:
				if basename == 'base' or int(basename) in AAFConfig.allowedRatingClass:
					component_exists['ogg'] = True
			except ValueError:
				pass

		elif not component_exists['cover'] and ext == '.jpg':
			if _isValidCoverFn(basename):
				component_exists['cover'] = True
		
		elif not component_exists['songlist']:
			if _isValidSonglistFn(basename, ext):
				component_exists['songlist'] = True
				
	return '、'.join([ _componentNames[key] for key in component_exists if not component_exists[key] ])

def _openSonglistFromZip(zip: ZipFile) -> nullcontext | IO[bytes]:
	'''
	尝试在`ZipFile`对象中找到并打开唯一的`songlist`文件。

	参数
	- `zip`: `ZipFile`，已打开的压缩包对象。

	返回值
	- `nullcontext`: 没能找到`songlist`文件，或是`songlist`不唯一。
	- `IO[bytes]`: 找到唯一`songlist`时，该文件对应的上下文管理器。
	
	相关配置项
	- `strictSonglistMatch`: 严格匹配开关。启用时，文件名必须为`songlist`；否则可以为`songlist`+文件后缀名。
	- `allowedSonglistExts`: 仅启用严格匹配时生效。包含所有可被识别为`songlist`的文件后缀名。
	'''
	namelist = zip.namelist()

	if AAFConfig.strictSonglistMatch:
		songlist_names = [ 'songlist' ]
	else:
		songlist_names = map(lambda x: f'songlist{x}', AAFConfig.allowedSonglistExts)
	
	songlist_exists = []
	
	for name in songlist_names:
		if name in namelist:
			songlist_exists.append(name)
	
	return nullcontext() if len(songlist_exists) != 1 else zip.open(songlist_exists[0], 'r')

def checkChartpackCompleteness() -> bool:
	'''
	查找其`raw`子文件夹中的全部zip文件，并逐个检查其是否含有所需的全部组成部分。

	返回值
	- `bool`，是否全部zip文件均通过测试。
	'''
	all_passed = True

	chartpack_path = os.path.join(AAFConfig.rootPath, 'raw')

	entries = list(os.scandir(chartpack_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_file() or not entry.name.lower().endswith('.zip'):
			logger.setContext(entry.path, getStepName()).info(f'冗余文件')
			continue
		
		try:
			with ZipFile(entry.path, 'r') as zip:
				namelist = zip.namelist()
				lost_components = _findMissingComponents(namelist)
					
				if lost_components:
					logger.setContext(entry.path, getStepName()).error(f'未找到合法的 {lost_components}')
					all_passed = False
	
		except BadZipFile as e:
			logger.setContext(entry.path, getStepName()).error(f'压缩包已损坏：{e}')
			all_passed = False
			continue

	return all_passed

def unpackChartpacks() -> bool:
	'''
	查找其`raw`子文件夹中的全部zip文件，并：
	- 逐个检查其`songlist`是否唯一。
	- 如果唯一，检查其`songlist`是否为合法JSON、字典。
	- 如果是，检查其`id`键值对的存在性。
	- 如果存在，尝试记录到待解压列表。
	- 以上任意步骤失败，则当前zip文件检查立即失败并终止，然后继续下一个zip文件的检查，直到遍历完成。

	所有zip检查均成功时：
	- 检查待解压列表，如果有多个同`id`的zip文件，则在其末尾随机添加内容，以确保键不相同。
	- 然后将它们解压到`unzipped`。

	返回值
	- `bool`，是否全部zip文件均完成解压。

	相关配置项
	- `allowSonglistTailComma`，启用时允许songlist末尾有逗号。
	'''
	all_succeeded = True
	all_passed = True

	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')
	chartpack_path = os.path.join(AAFConfig.rootPath, 'raw')

	zip_dict = {}

	entries = list(os.scandir(chartpack_path))
	for entry in tqdm(entries, desc=getStepName()+'/check', leave=False):
		if not entry.is_file() or not entry.name.lower().endswith('.zip'):
			continue
			
		try:
			zip_path = entry.path
			with ZipFile(zip_path, 'r') as zip:
				with _openSonglistFromZip(zip) as songlist_file:
					if songlist_file is None:
						logger.setContext(entry.path, getStepName()).error(f'未能找到 songlist, 或存在多个 songlist')
						all_passed = False
						continue

					songlist_raw = songlist_file.read().decode('utf-8')

		except BadZipFile as e:
			logger.setContext(entry.path, getStepName()).error(f'压缩包已损坏：{e}')
			all_passed = False
			continue
			
		try:
			if AAFConfig.allowSonglistTailComma:
				songlist_raw = songlist_raw.rstrip(',')
			
			songlist = json.loads(songlist_raw)

			if type(songlist) is not dict:
				logger.setContext(entry.path, getStepName()).error(f'songlist 应当为 JSON 词典')
				all_passed = False
				continue
				
			if 'id' not in songlist:
				logger.setContext(entry.path, getStepName()).error(f'songlist 缺少 "id" 字段')
				all_passed = False
				continue
			
			songid = songlist['id']
			if type(songid) is not str:
				logger.setContext(entry.path, getStepName()).error(f'songlist.id 必须为 str')
				all_passed = False
				continue
			
			if songid not in zip_dict:
				zip_dict[songid] = []
			zip_dict[songid].append((zip_path, songid))

		except json.JSONDecodeError as e:
			logger.setContext(entry.path, getStepName()).error(f'songlist 不是合法的 JSON: {e}')
			all_passed = False
			continue
	
	if all_passed:
		to_be_unzipped = {}

		for songs in zip_dict.values():
			if len(songs) == 1:
				zip_path, songid = songs[0]
				to_be_unzipped[songid] = zip_path
				continue
			
			_ALPHABET = 'qwertyuiopasdfghjklzxcvbnm'
			for (zip_path, songid) in songs:
				while True:
					new_songid = songid + '_' + _ALPHABET[randint(0, 25)] + _ALPHABET[randint(0, 25)]
					if new_songid not in to_be_unzipped:
						break
				
				to_be_unzipped[new_songid] = zip_path
		
		items = list(to_be_unzipped.items())
		for songid, zip_path in tqdm(items, desc=getStepName()+'/unzip', leave=False):
			target_path = os.path.join(unzipped_path, songid)
			try:
				with ZipFile(zip_path, 'r') as zip:
					os.makedirs(target_path, exist_ok=True)
					zip.extractall(target_path)
				
				if AAFConfig.allowSonglistTailComma:
					for entry in os.scandir(target_path):
						if not entry.name.startswith('songlist'):
							continue
						
						with open(entry.path, 'r', encoding='utf-8') as f:
							songlist_raw = f.read()
						os.remove(entry.path)
						songlist_raw = songlist_raw.rstrip(',')
						with open(entry.path, 'w', encoding='utf-8') as f:
							f.write(songlist_raw)
				
			except BadZipFile as e:
				logger.setContext(zip_path, getStepName()).error(f'压缩包已损坏：{e}')
				all_succeeded = False
			except Exception as e:
				logger.setContext(zip_path, getStepName()).error(f'解压缩时发生错误：{e}')
				all_succeeded = False

	else:
		all_succeeded = False

	return all_succeeded