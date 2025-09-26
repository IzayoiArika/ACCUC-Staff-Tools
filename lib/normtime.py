import os
import json
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import *

def normalizeFileTime() -> bool:
	'''
	统一所有文件（夹）的最后修改时间为指定值。

	参数
	- `path`: 路径
	'''
	all_succeeded = True
	time = AAFConfig.unitedFileEditTime

	for root, _, files in os.walk(AAFConfig.rootPath):
		try:
			os.utime(root, (time, time))
		except Exception as e:
			logger.setContext(root, getStepName()).error(f'处理文件夹时发生错误: {e}')
			all_succeeded = False

		for filename in files:
			file_path = os.path.join(root, filename)
			try:
				os.utime(file_path, (time, time))
			except Exception as e:
				logger.setContext(filename, getStepName()).error(f'处理文件时发生错误: {e}')
				all_succeeded = False
	
	return all_succeeded