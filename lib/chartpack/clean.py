import os
import shutil
from tqdm import tqdm
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName

def cleanRootPath() -> bool:
	'''
	删除其除`raw`、`foolish_covers`子目录外的所有内容。

	返回值
	- `bool`，是否全部删除成功。
	'''
	all_succeeded = True

	entries = list(os.scandir(AAFConfig.rootPath))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		try:
			if not entry.is_dir():
				os.remove(entry)
			elif entry.name == 'logs':
				continue
			elif entry.name not in ['raw', 'foolish_covers']:
				shutil.rmtree(entry)
		except OSError as e:
			logger.setContext(entry.path, getStepName()).error(f'无法删除此路径：{e}')
			all_succeeded = False
	
	return all_succeeded
	
def buildFolderStructure() -> bool:
	'''
	在其下根据本项目需求创建完整的文件夹结构。

	返回值
	- `bool`，是否全部创建成功。
	'''
	all_succeeded = True
	dirs = [
		'./unzipped',
		'./collected',
		'./collected/img/bg',
		'./collected/songs',
		'./chartpacks',
		'./videos',
		'./data',
		'./logs'
	]

	for dir in tqdm(dirs, desc=getStepName(), leave=False):
		target_dir = os.path.join(AAFConfig.rootPath, dir)
		try:
			os.makedirs(target_dir, exist_ok=True)
		except OSError as e:
			logger.setContext(target_dir, getStepName()).error(f'无法创建此路径：{e}')
			all_succeeded = False
	
	return all_succeeded