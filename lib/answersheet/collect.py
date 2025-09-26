import os
import json
from tqdm import tqdm
from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.worksheet.worksheet import Worksheet
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName, getDiffStr

def _strWhenNotNone(x):
	return str(x) if x is not None else None

def _processExcelSheet(worksheet: Worksheet, contents, tqdm_name: str):
	"""
	处理单个工作表，填充内容并处理合并单元格。
	
	参数
	- `worksheet`: 工作表对象
	- `contents`: 工作表内容

	备注
	- 该函数由AI生成，人工修改，不对其稳定性等做任何保证。
	"""
	merge_info = {}  # 格式: {列索引: (起始行, 结束行)}

	total_iters = sum([ len(line) for line in contents ])
	
	# 行列索引从 1 开始
	with tqdm(total=total_iters, desc=tqdm_name+'/fill', leave=False) as bar:
		for row_idx, line in enumerate(contents, 1):  # 行索引从1开始
			for col_idx, cell in enumerate(line, 1):  # 列索引从1开始
				if cell is not None:
					worksheet.cell(row=row_idx, column=col_idx, value=cell)
					
					# 设置单元格格式以支持换行
					worksheet.cell(row=row_idx, column=col_idx).alignment = Alignment(
						wrap_text=True, vertical='top'
					)
					
					# 检查是否需要结束一个合并区域
					if col_idx in merge_info:
						start_row, _ = merge_info[col_idx]
						# 只有当合并区域包含多行时才实际合并
						if row_idx - 1 > start_row:
							worksheet.merge_cells(
								start_row=start_row, start_column=col_idx,
								end_row=row_idx - 1, end_column=col_idx
							)
						del merge_info[col_idx]  # 移除已处理的合并信息
				else:
					# 处理None单元格（需要合并）
					if col_idx not in merge_info:
						# 开始一个新的合并区域
						merge_info[col_idx] = (row_idx - 1, row_idx)
					else:
						# 扩展现有的合并区域
						start_row, _ = merge_info[col_idx]
						merge_info[col_idx] = (start_row, row_idx)
				
				bar.update(1)
	
	# 处理工作表末尾的合并区域
	merge_info_items = list(merge_info.items())
	for col_idx, (start_row, end_row) in tqdm(merge_info_items, desc=tqdm_name+'/merge', leave=False):
		if end_row > start_row:
			worksheet.merge_cells(
				start_row=start_row, start_column=col_idx,
				end_row=end_row, end_column=col_idx
			)

def tabulateAnswerSheet() -> bool:
	'''
	读取`data/songlist.json`和`data/event_infos.json`，整理出答题卡草稿。

	返回值
	- `bool`，是否成功处理完毕。
	'''
	data_path = os.path.join(AAFConfig.rootPath, 'data')
	songlist_path = os.path.join(data_path, 'songlist.json')
	event_infos_path = os.path.join(data_path, 'event_infos.json')

	try:
		with open(songlist_path, 'r', encoding='utf-8') as f:
			songlist = json.load(f)
	except json.JSONDecodeError as e:
		logger.setContext(songlist_path, getStepName()).error(f'读取文件时发生错误：{e}')
		return False

	try:
		with open(event_infos_path, 'r', encoding='utf-8') as f:
			event_infos = json.load(f)
	except json.JSONDecodeError as e:
		logger.setContext(event_infos_path, getStepName()).error(f'读取文件时发生错误：{e}')
		return False
	
	songlist: dict
	event_infos: dict

	songs: list = songlist['songs']

	song_infos = {}
	charter_infos = {}

	for song in tqdm(songs, desc=getStepName()+'/collect', leave=False):
		song: dict

		songid = song['id']
		event_info: dict = event_infos[songid]

		live_id = event_info['live_id']
		live_session = event_info['live_session']

		charters = event_info['charters']
		is_bonus = event_info['is_bonus']
		for charter in charters:
			if charter not in charter_infos:
				charter_infos[charter] = {
					'normal': 0,
					'bonus': 0
				}
			charter_infos[charter]['bonus' if is_bonus else 'normal'] += 1
		
		song_info = {
			'live_id': live_id,
			'live_session': live_session,
			'id': songid,
			'title': song['title_localized']['en'],
			'artist': song['artist'],
			'difficulties': song['difficulties'],
			'charters': charters
		}

		song_infos[songid] = song_info

	song_sheet = [
		['序号', '场次', 'ID', '曲名', '曲师', '谱师名义', '标定等级', '质量分', '谱师']
	]

	song_info_items = list(song_infos.items())
	song_info_items.sort(key=lambda x: x[1]['live_id'])
	for songid, song_info in tqdm(song_info_items, desc=getStepName()+'/organizeSongSheet', leave=False):
		diffs = []
		for diff in song_info['difficulties']:
			rating = diff['rating']
			if rating != -1:
				diffs.append(diff)
		
		diffs.sort(key=lambda x: x['ratingClass'])

		for idx, diff in enumerate(diffs):
			charter = diff['chartDesigner']
			line = list(map(_strWhenNotNone, [
				song_info['live_id'], song_info['live_session'], songid, song_info['title'], song_info['artist'],
				charter, getDiffStr(diff), '', ', '.join(song_info['charters'])
			] if not idx else [
				None, None, None, None, None, charter, getDiffStr(diff), '', None
			]))

			song_sheet.append(line)

	charter_sheet = [
		['谱师', '参赛', 'Bonus', '总计']
	]
	
	charter_info_items = list(charter_infos.items())
	charter_info_items.sort(key=lambda x: x[0])
	for charter, charter_info in tqdm(charter_info_items, desc=getStepName()+'/organizeCharterSheet', leave=False):
		normal_cnt = charter_info['normal']
		bonus_cnt = charter_info['bonus']
		total_cnt = normal_cnt + bonus_cnt
		line = list(map(_strWhenNotNone, [
			charter, normal_cnt, bonus_cnt, total_cnt
		]))

		charter_sheet.append(line)
	
	wb = Workbook()

	default_sheet = wb.active
	wb.remove(default_sheet)
	
	ws1 = wb.create_sheet(title='答题卡')
	ws2 = wb.create_sheet(title='谱师信息')

	for (worksheet, content, name) in [
		(ws1, song_sheet, '/writeSongSheet'),
		(ws2, charter_sheet, '/writeCharterSheet'),
	]:
		_processExcelSheet(worksheet, content, tqdm_name=getStepName()+name)
	
	excel_path = os.path.join(data_path, 'answer_sheet_template_raw.xlsx')
	try:
		wb.save(excel_path)
	except Exception as e:
		logger.setContext(excel_path, getStepName()).error(f'写入文件时发生错误：{e}')
		return False

	return True