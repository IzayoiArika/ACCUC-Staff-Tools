import os
import shutil
import logging
from lib.utils.config import *
from logging.handlers import RotatingFileHandler

class AAFToolLogger:
	def __init__(self):
		self.logger = None
		self.file_path = ''
		self.step_name = ''
	
	def init(self, name: str='AAF/ACC Staff Tool'):
		self.logger = logging.getLogger(name)
		self.logger.setLevel(logging.DEBUG)
		
		if self.logger.handlers:
			return
			
		formatter = logging.Formatter('%(message)s')

		logs_path = os.path.join(AAFConfig.rootPath, 'logs')
		debug_log_path = os.path.join(logs_path, 'debug.log')
		error_log_path = os.path.join(logs_path, 'error.log')

		if os.path.exists(logs_path):
			shutil.rmtree(logs_path)

		os.makedirs(logs_path)
		with open(debug_log_path, 'w') as _:
			pass
		with open(error_log_path, 'w') as _:
			pass

		debug_handler = RotatingFileHandler(
			debug_log_path, maxBytes=10*1024*1024, backupCount=5
		)
		debug_handler.setLevel(logging.DEBUG)
		debug_handler.setFormatter(formatter)
		
		error_handler = RotatingFileHandler(
			error_log_path, maxBytes=10*1024*1024, backupCount=5
		)
		error_handler.setLevel(logging.WARNING)
		error_handler.setFormatter(formatter)
		
		self.logger.addHandler(debug_handler)
		self.logger.addHandler(error_handler)
	
	def setContext(self, file_path: str, step_name: str):
		self.file_path = file_path
		self.step_name = step_name
		return self
	
	def _fmsg(self, log_level: str, msg) -> str:

		try:
			short_path = os.path.relpath(self.file_path, AAFConfig.rootPath)
		except ValueError:
			short_path = self.file_path
		
		return f"[{log_level}] {short_path}: in step {self.step_name}\n{msg}\n"

	def debug(self, msg):
		if self.logger is None:
			raise ValueError(f'logger not initialized')
		
		fmsg = self._fmsg("DEBUG", msg)
		self.logger.debug(fmsg)
	
	def info(self, msg):
		if self.logger is None:
			raise ValueError(f'logger not initialized')
		
		fmsg = self._fmsg("INFO", msg)
		self.logger.info(fmsg)
	
	def warning(self, msg):
		if self.logger is None:
			raise ValueError(f'logger not initialized')
		
		fmsg = self._fmsg("WARNING", msg)
		self.logger.warning(fmsg)
	
	def error(self, msg):
		if self.logger is None:
			raise ValueError(f'logger not initialized')
		
		fmsg = self._fmsg("ERROR", msg)
		self.logger.error(fmsg)
	
	def critical(self, msg):
		if self.logger is None:
			raise ValueError(f'logger not initialized')
		
		fmsg = self._fmsg("CRITICAL", msg)
		self.logger.error(fmsg)

logger = AAFToolLogger()