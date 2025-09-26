import os
import json
import inspect
from io import FileIO
from functools import wraps

class AAFConfigClass:
	def __init__(self):
		self.configs = {}
		try:
			config_path = os.path.join(os.path.dirname(__file__), '../..', 'configs.json')
			config_path = os.path.normpath(config_path)
			with open(config_path, 'r', encoding='utf-8') as f:
				self.load(f)
		except Exception as e:
			raise FileNotFoundError(config_path)

	def get(self, name, default=None):
		return self.configs.get(name, default)

	def bgsSideKeys(self):
		return tuple(
			map(
				lambda x: f'bgsSide{x}',
				self.configs.get('songlistAllowedSides', [])
			)
		)

	def __getattr__(self, name):
		attr = self.configs.get(name)
		if attr is None:
			raise MissingNecessaryAAFConfigError(missing_keys=[name])
		return attr
	
	def load(self, f: FileIO):
		configs = json.load(f)
		if type(configs) is not dict:
			raise ValueError('config must be a dict')
		
		self.configs = configs

class MissingNecessaryAAFConfigError(KeyError):
	def __init__(self, missing_keys: list[str] = [], *args):
		self.missing_keys = missing_keys
		super().__init__(*args)

	def __str__(self):
		return f'Missing necessary configurations in AAFConfig: {", ".join(self.missing_keys)}'

def requiredConfigs(*keys):
	'''
	装饰器工厂函数，检查`AAFConfig`是否包含所有必需的键。
		
	参数
	- `*keys`: 一系列`str`，必需的配置键名

	备注
	- 该函数由AI生成，人工修改，不对其稳定性等做任何保证。
	'''
	def decorator(func):
		# 获取函数签名以保留元数据
		sig = inspect.signature(func)
		
		@wraps(func)
		def wrapper(*args, **kwargs):
			# 检查缺失的配置项
			lost_keys = []
			for key in keys:
				if type(key) is not str:
					raise TypeError(f'type of "key" should be str')
				if key not in AAFConfig.configs:
					lost_keys.append(key)
			
			if lost_keys:
				raise MissingNecessaryAAFConfigError(lost_keys)
			
			# 所有配置项都存在，调用原函数
			return func(*args, **kwargs)
		
		# 保留函数签名
		wrapper.__signature__ = sig
		return wrapper
	
	return decorator

AAFConfig = AAFConfigClass()