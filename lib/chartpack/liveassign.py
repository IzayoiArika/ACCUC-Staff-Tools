import os
import json
import math
import random
from tqdm import tqdm
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName

def assignLiveIdAndSession() -> bool:
	'''
	读取`data/event_infos.json`，为它们随机分配开盒编号。

	返回值
	- `bool`，是否成功处理完毕。
	'''
	data_path = os.path.join(AAFConfig.rootPath, 'data')
	event_infos_path = os.path.join(data_path, 'event_infos.json')

	try:
		with open(event_infos_path, 'r', encoding='utf-8') as f:
			event_infos = json.load(f)
	except json.JSONDecodeError as e:
		logger.setContext(event_infos_path, getStepName()).error(f'读取文件时发生错误：{e}')
		return False
	
	event_infos: dict
	keys = list(event_infos.keys())
	random.shuffle(keys)

	# 分配开盒编号
	cnt_a, cnt_b = 1, 1
	for key in tqdm(keys, desc=getStepName()+'/id', leave=False):
		info = event_infos[key]
		if info['is_bonus']:
			info['live_id'] = f'B{cnt_b:02d}'
			cnt_b += 1
		else:
			info['live_id'] = f'A{cnt_a:02d}'
			cnt_a += 1
		
		# 提前删除开盒场次，方便后续重新分配
		if 'live_session' in info:
			del info['live_session']
	
	# 分配开盒场次
	live_cnt = AAFConfig.liveSessionCount
	assigned_songs = AAFConfig.liveSessionAssignedSongs
	song_cnt = len(keys)
	session_cnt = math.ceil(song_cnt / live_cnt)
	groups = [ [] for _ in range(live_cnt) ]

	for id, forced_group in assigned_songs.items():
		if id not in keys:
			logger.setContext(AAFConfig.rootPath, getStepName()).error(f'预指定强制分配的歌曲 ID: {id} 不存在')
			continue

		groups[forced_group].append(id)
		event_infos[id]['live_session'] = forced_group

	for id in tqdm(keys, desc=getStepName()+'/session', leave=False):
		event_info = event_infos[id]
		if 'live_session' in event_info:
			continue # 已强制分配场次
		
		avail_group_idxs = [ idx for idx in range(live_cnt) if len(groups[idx]) < session_cnt ]
		idx_choice = random.choice(avail_group_idxs)

		event_info['live_session'] = idx_choice
		groups[idx_choice].append(id)

	try:
		with open(event_infos_path, 'w', encoding='utf-8') as f:
			json.dump(event_infos, f, ensure_ascii=False, indent=4)
	except Exception as e:
		logger.setContext(event_infos_path, getStepName()).error(f'写入文件时发生错误：{e}')
		return False

	return True