import os
import json
import shutil
from tqdm import tqdm
from lib.utils.config import AAFConfig, requiredConfigs
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName
from lib.chartpack.assets.aff.objects import *

def checkAndCopyAffs() -> bool:
	'''
	遍历`unzipped`全部子文件夹，根据`songlist`查找所有必需的AFF文件，然后检查它们是否合法，并另存到`collected`的同名子文件夹。

	返回值
	- `bool`，是否所有AFF文件均处理完毕。

	相关配置项
	- `allowedRatingClass`，用于检查谱面是否有效。
	'''
	all_succeeded = True

	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')
	collected_path = os.path.join(AAFConfig.rootPath, 'collected', 'songs')

	entries = list(os.scandir(unzipped_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_dir():
			continue
		
		songid = entry.name
		songlist_path = os.path.join(entry, 'songlist')
		try:
			with open(songlist_path, 'r', encoding='utf-8') as f:
				songlist = json.load(f)
		except Exception as e:
			msg = f'打开文件时发生错误：{e}'
			logger.setContext(songlist_path, getStepName()).error(msg)
			continue
		
		announced = []
		activated = []
		for diff in songlist['difficulties']:
			rtclass = diff['ratingClass']
			if diff['rating'] != -1:
				activated.append(rtclass)
			announced.append(rtclass)

		valid_affs = []
		for subentry in os.scandir(entry):
			subname = subentry.name
			if not subentry.is_file() or not subname.lower().endswith('.aff'):
				continue
			
			basename, _ = os.path.splitext(subname)
			try:
				bn_rtclass = int(basename)
				if bn_rtclass not in announced:
					if bn_rtclass not in AAFConfig.allowedRatingClass:
						raise ValueError()
					
					msg = f'songlist 中未声明 ratingClass {basename}，但找到了对应的 AFF 文件'
					logger.setContext(subentry.path, getStepName()).error(msg)
					all_succeeded = False
					continue
				elif bn_rtclass not in activated:
					msg = f'songlist 中未启用 ratingClass {basename}，但找到了对应的 AFF 文件'
					logger.setContext(subentry.path, getStepName()).error(msg)
					all_succeeded = False
					continue
					
			except ValueError:
				msg = f'无法将 {subname} 识别为某个 ratingClass 对应的 AAF 文件'
				logger.setContext(subentry.path, getStepName()).error(msg)
				all_succeeded = False
				continue

			for activated_diff in activated:
				aff_expected_path = os.path.join(entry, f'{activated_diff}.aff')
				if not os.path.exists(aff_expected_path):
					msg = f'songlist 中启用了 ratingClass {activated_diff}，但未找到对应的 AFF 文件'
					logger.setContext(subentry.path, getStepName()).error(msg)
					all_succeeded = False
					continue

			aff = Aff.load(subentry.path)
			if aff is None:
				all_succeeded = False
				continue
			
			if not _verifyAff(aff, subentry.path):
				all_succeeded = False
				continue
			
			valid_affs.append(subname)
		
		if not valid_affs:
			msg = f'未找到任何有效的AFF文件'
			logger.setContext(entry.path, getStepName()).error(msg)
			all_succeeded = False
			continue

		for aff_name in valid_affs:
			original_path = os.path.join(entry, aff_name)
			target_path = os.path.join(collected_path, songid, aff_name)
			try:
				folder_path = os.path.dirname(target_path)
				os.makedirs(folder_path, exist_ok=True)
				shutil.copy2(original_path, target_path)
			except Exception as e:
				logger.setContext(entry.path, getStepName()).error(f'复制文件时出错：{e}')
				all_succeeded = False

	return all_succeeded

def _verifyAff(aff: Aff, aff_path: str) -> bool:
	'''
	检查给定AFF对象是否符合参赛要求。

	备注
	- `aff_path`仅用于错误日志记录。
	'''
	all_passed = True
	aff_basename = os.path.basename(aff_path)

	_TPDF = 'TimingPointDensityFactor'
	if _TPDF in aff.attributes:
		tpdf = aff.attributes[_TPDF]
		if tpdf < 0.5 or tpdf > 2:
			msg = f'TimingPointDensityFactor 应在 [0.5, 2] 区间内（当前：{tpdf}）'
			logger.setContext(aff_path, getStepName()).error(msg)
			all_passed = False

	for group in aff.groups:
		if group.angle_x != 0:
			msg = f'第 {group.ln} 行 TimingGroup 不得使用anglex'
			logger.setContext(aff_path, getStepName()).error(msg)
			all_passed = False
		if group.angle_y != 0:
			msg = f'第 {group.ln} 行 TimingGroup 不得使用angley'
			logger.setContext(aff_path, getStepName()).error(msg)
			all_passed = False
		
		for event in group.events:
			if isinstance(event, Arc):
				if event.arc_type == 'designant':
					msg = f'第 {event.ln} 行 Arc 不得使用 designant 红线'
					logger.setContext(aff_path, getStepName()).error(msg)
					all_passed = False
					
				if event.smoothness is not None:
					msg = f'第 {event.ln} 行 Arc 不得使用 smoothness 参数'
					logger.setContext(aff_path, getStepName()).error(msg)
					all_passed = False
					
			elif isinstance(event, Scenecontrol):
				if event.sc_type in ['arcahvdebris', 'arcahvdistort']:
					msg = f'第 {event.ln} 行 Scenecontrol 不得使用 {event.sc_type} 类型'
					logger.setContext(aff_path, getStepName()).error(msg)
					all_passed = False
					
			elif isinstance(event, ScaledArctap):
				msg = f'{aff_basename} 第 {event.ln} 行 ScaledArctap 违规'
				logger.setContext(aff_path, getStepName()).error(msg)
				all_passed = False

	return all_passed