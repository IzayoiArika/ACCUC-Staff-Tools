'''
本模块用于开发环境中的调试。
'''

import os
import json
import random
from tqdm import tqdm
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName

def _generateRandomNames(min_len=5, max_len=15, min_cnt=10, max_cnt=20):
	return [''.join(['qwertyuiopasdfghjklzxcvbnm'[random.randint(0, 25)] for _ in range(random.randint(min_len, max_len))]) for __ in range(random.randint(min_cnt, max_cnt))]

def writeRandomEventInfo() -> bool:
	path = AAFConfig.rootPath

	unzipped_path = os.path.join(path, 'unzipped')

	entries = list(os.scandir(unzipped_path))

	names = _generateRandomNames()

	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_dir():
			continue

		songlist_path = os.path.join(entry, 'songlist')
		try:
			with open(songlist_path, 'r', encoding='utf-8') as f:
				songlist = json.load(f)
		except Exception as e:
			logger.setContext(songlist_path, getStepName()).error(f'打开文件时发生错误：{e}')
			continue

		event_info = {
			'is_bonus': bool(random.randint(0, 1)),
			'charters': random.sample(names, random.randint(1, 2))
		}
		songlist['event_info'] = event_info
		
		try:
			with open(songlist_path, 'w', encoding='utf-8') as f:
				json.dump(songlist, f, ensure_ascii=False, indent=4)
		except Exception as e:
			logger.setContext(songlist_path, getStepName()).error(f'写入文件时发生错误：{e}')
			continue

	return True