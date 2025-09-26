import json
from lib.utils.config import *
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName, isAllAscii

class SonglistFieldVerifier:
	def __init__(self, fields: list[str], verifier=None, std: bool=True, optional: bool=False):
		'''
		参数
		- `*fields`: `list[str]`，表示需要检查的字段。
		- `verifier`: 表示用于校验的函数。
		- `std`: `bool`，表示该检查是否为标准`songlist`必须进行的检查。
		- `optional`: `bool`，表示该检查是否可选。
		'''
		self.fields = fields
		self.verifier = verifier if verifier is not None else lambda path, songlist_path, args: True
		self.std = std
		self.optional = optional
	
	def isOptional(self) -> bool:
		return self.optional
	
	def isStandardField(self) -> bool:
		return self.std
	
	def verify(self, songlist_path: str, dict_obj: dict) -> bool:
		values = []
		for field in self.fields:
			values.append(dict_obj.get(field))
		return (self.verifier)(songlist_path, tuple(values))
SFV = SonglistFieldVerifier

def getDigest(data_str: str) -> str:
	'''
	返回给定字符串的某种基于DJB2算法得到的十六进制摘要字符串。

	参数
	- `data_str`: 待处理字符串。

	返回值
	- `str`，摘要值。
	
	相关配置项
	- `digestBlockSize`: 处理摘要时的块大小。这会影响盐值插入的密度和位置。
	- `digestStrLength`: 最终摘要**字符串**的长度。由于返回值是十六进制形式，**实际的摘要长度为该配置项值的4倍。**
	- `digestSalts`: 处理摘要时添加的盐值列表。
	'''
	def djb2(s):
		hash_val = 5381
		for char in s:
			hash_val = ((hash_val << 5) + hash_val) + ord(char)
			hash_val &= 0xFFFFFFFF
		return format(hash_val, '08x')
	
	block_size = AAFConfig.digestBlockSize
	strlen = AAFConfig.digestStrLength
	salts = AAFConfig.digestSalts

	parts = []
	total_blocks = (len(data_str) + block_size - 1) // block_size
	
	for i in range(total_blocks):
		start = i * block_size
		end = start + block_size
		block = data_str[start:end]
		
		data = salts[i % len(salts)] + block
		hash = djb2(data)
		parts.append(hash)
	
	checksum = ''.join(parts)
	while len(checksum) < strlen:
		checksum = checksum + djb2(checksum)
	return checksum[-strlen:]

def findIndentationErrorLines(songlist_raw: str) -> list[int]:
	'''
	给定原始`songlist`字符串，查找其中不符合缩进要求的行号。

	参数
	- `songlist_raw`: `str`，原始`songlist`字符串。

	返回值
	- `list[int]`，所有不符合缩进要求的行号。
	
	相关配置项
	- `songlistIndentSpaces`: `songlist`单层缩进的空格数。
	'''
	indent_err_lines = []

	lines = songlist_raw.split('\n')
	for line_idx, line in enumerate(lines):
		i = 0
		while i < len(line) and line[i] == ' ':
			i += 1
		if i % AAFConfig.songlistIndentSpaces != 0:
			indent_err_lines.append(line_idx)

	return indent_err_lines

def isValidSongID(id: str) -> bool:
	'''
	检查给定字符串是否为合法的歌曲ID（无大写字母的纯ASCII标识符）。
	'''
	return isAllAscii(id) and str.isidentifier(id) and str.lower(id) == id

def checkId(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`id`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	- 这一步不检查`id`是否与文件夹名匹配。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	songid, = args

	if type(songid) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.id 的类型应当为 str')
		return False
	
	songid: str
	if not isValidSongID(songid):
		logger.setContext(songlist_path, getStepName()).error(f'songlist.id 必须为无大写字母的纯ASCII标识符。')
		return False
	
	return True

def checkTitleLocalized(songlist_path: str, args: list[str], diffidx: int | None=None) -> bool:
	'''
	检查`songlist`或某`difficulty`的`title_localized`字段是否合法。

	部分参数
	- `diffidx`: `int | None`，为`None`时表示正在检查全局`title_localized`，否则表示正在检查`difficulties`第`diffidx`个元素的`title_localized`。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	
	相关配置项
	- `songlistAllowedLanguageCodes`: `songlist`可以识别的语言代码。
	'''
	field_name = 'songlist.' + (f'difficulties[{diffidx}].' if diffidx else '') + 'title_localized'

	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	titles, = args

	if type(titles) is not dict:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型必须为 dict')
		return False
	
	titles: dict
	if 'en' not in titles.keys():
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 缺少键 "en"')
		return False
	
	all_succeeded = True
	langcodes = AAFConfig.songlistAllowedLanguageCodes
	for key, value in titles.items():
		if key not in langcodes:
			logger.setContext(songlist_path, getStepName()).error(f'{field_name} 含有无法识别的语言代码 "{key}"')
			all_succeeded = False
			continue

		if type(value) is not str:
			logger.setContext(songlist_path, getStepName()).error(f'{field_name}.{key} 的类型必须为 str')
			all_succeeded = False
			continue
	
	return all_succeeded

def checkArtist(songlist_path: str, args: list[str], diffidx: int | None=None) -> bool:
	'''
	检查`songlist`的`artist`字段是否合法。

	部分参数
	- `diffidx`: `int | None`，为`None`时表示正在检查全局`title_localized`，否则表示正在检查`difficulties`第`diffidx`个元素的`title_localized`。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	field_name = 'songlist.' + (f'difficulties[{diffidx}].' if diffidx else '') + 'artist'

	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	artist, = args

	if type(artist) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 str')
		return False
	
	return True

def checkBpm(songlist_path: str, args: list[str], diffidx: int | None=None) -> bool:
	'''
	检查`songlist`的`bpm`字段是否合法。

	部分参数
	- `diffidx`: `int | None`，为`None`时表示正在检查全局`title_localized`，否则表示正在检查`difficulties`第`diffidx`个元素的`title_localized`。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	field_name = 'songlist.' + (f'difficulties[{diffidx}].' if diffidx else '') + 'bpm'

	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	bpm, = args

	if type(bpm) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 str')
		return False
	
	return True

def checkBpmBase(songlist_path: str, args: list[str], diffidx: int | None=None) -> bool:
	'''
	检查`songlist`的`bpm_base`字段是否合法。

	部分参数
	- `diffidx`: `int | None`，为`None`时表示正在检查全局`title_localized`，否则表示正在检查`difficulties`第`diffidx`个元素的`title_localized`。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	field_name = 'songlist.' + (f'difficulties[{diffidx}].' if diffidx else '') + 'bpm_base'

	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	bpm_base, = args

	if type(bpm_base) not in (int, float):
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 int 或 float')
		return False
	
	bpm_base = float(bpm_base)
	if bpm_base <= 0:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 应当大于 0')
		return False
	
	return True

def checkSet(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`set`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	
	相关配置项
	- `songlistSet`: `songlist`要求的`set`。
	- `onlyDoStdSonglistCheck`: 启用时，不再检查`set`是否与`songlistSet`一致。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	songset, = args

	if type(songset) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.set 的类型应当为 str')
		return False
	
	if AAFConfig.onlyDoStdSonglistCheck:
		return True
	
	songset: str
	if songset != AAFConfig.songlistSet:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.set 的值应当为 "{AAFConfig.songlistSet}"')
		return False
	
	return True

def checkPurchase(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`purchase`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	
	相关配置项
	- `songlistPurchase`: `songlist`要求的`purchase`。
	- `onlyDoStdSonglistCheck`: 启用时，不再检查`purchase`是否与`songlistPurchase`一致。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	purchase, = args

	if type(purchase) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.purchase 的类型应当为 str')
		return False
	
	if AAFConfig.onlyDoStdSonglistCheck:
		return True
	
	purchase: str
	if purchase != AAFConfig.songlistPurchase:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.purchase 的值应当为 "{AAFConfig.songlistPurchase}"')
		return False
	
	return True

def checkDate(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`date`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	
	相关配置项
	- `songlistDate`: `songlist`要求的`date`。
	- `onlyDoStdSonglistCheck`: 启用时，不再检查`date`是否与`songlistDate`一致。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	date, = args

	if type(date) is not int:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.date 的类型应当为 int')
		return False
	
	if AAFConfig.onlyDoStdSonglistCheck:
		return True
	
	date: str
	if date != AAFConfig.songlistDate:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.date 的值应当为 "{AAFConfig.songlistDate}"')
		return False
	
	return True

def checkVersion(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`version`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	
	相关配置项
	- `songlistVersion`: `songlist`要求的`version`。
	- `onlyDoStdSonglistCheck`: 启用时，不再检查`version`是否与`songlistVersion`一致。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	version, = args

	if type(version) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.version 的类型应当为 str')
		return False
	
	if AAFConfig.onlyDoStdSonglistCheck:
		return True
	
	version: str
	if version != AAFConfig.songlistVersion:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.version 的值应当为 "{AAFConfig.songlistVersion}"')
		return False
	
	return True

def checkSide(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`side`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	
	相关配置项
	- `songlistAllowedSides`: `songlist`允许的`side`。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	side, = args

	if type(side) is not int:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.side 的类型应当为 int')
		return False
	
	(side): int
	if (side) not in AAFConfig.songlistAllowedSides:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.side 的值应当是 {AAFConfig.songlistAllowedSides} 中的一个')
		return False
	
	return True

def isStandardBgs(bg: str) -> bool:
	'''
	检查给定的`bg`是否为官方背景。
	'''
	for side in AAFConfig.songlistAllowedSides:
		bgs_side = AAFConfig.get(f'bgsSide{side}')
		if bgs_side is None:
			raise KeyError(f'missing key "bgsSide{side}" in AAFConfig')
		
		if bg in bgs_side:
			return True
	return False

def checkBg(songlist_path: str, args: list[str], diffidx: int | None=None) -> bool:
	'''
	检查`songlist`的`bg`字段是否合法。

	部分参数
	- `diffidx`: `int | None`，为`None`时表示正在检查全局`title_localized`，否则表示正在检查`difficulties`第`diffidx`个元素的`title_localized`。


	可能抛出
	- `TypeError`: `*args`个数不为1时。
	- `KeyError`: 配置中缺失部分`side`的背景列表时。

	备注
	- `songlist_path`仅用于错误日志记录。
	- 该函数在`bg`不在官方列表中时，**不会**检查是否提供了对应的背景图片。
	
	相关配置项
	- `songlistAllowedSides`: `songlist`允许的`side`。
	'''
	field_name = 'songlist.' + (f'difficulties[{diffidx}].' if diffidx else '') + 'bg'

	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	bg, = args

	if type(bg) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 str')
		return False
	
	bg: str
	if isStandardBgs(bg):
		return True
	
	logger.setContext(songlist_path, getStepName()).info(f'{field_name} 的值 "{bg}" 不为官方背景')
	return True

def checkAudioPreviewInterval(songlist_path: str, args: list[str], diffidx: int | None=None) -> bool:
	'''
	检查`songlist`的`audioPreview`和`audioPreviewEnd`字段是否合法。

	部分参数
	- `diffidx`: `int | None`，为`None`时表示正在检查全局`title_localized`，否则表示正在检查`difficulties`第`diffidx`个元素的`title_localized`。

	可能抛出
	- `TypeError`: `*args`个数不为2时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	field_name_begin = 'songlist.' + (f'difficulties[{diffidx}].' if diffidx else '') + 'audioPreview'
	field_name_end = 'songlist.' + (f'difficulties[{diffidx}].' if diffidx else '') + 'audioPreviewEnd'

	if len(args) != 2:
		raise TypeError(f'expected list of len = 2, got list of len = {len(args)}')

	begin, end = args

	if type(begin) is not int:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name_begin} 的类型应当为 int')
		return False
	
	if type(end) is not int:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name_end} 的类型应当为 int')
		return False

	all_succeeded = True
	if begin < 0:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name_begin} 应当不小于 0')
		all_succeeded = False
	if end <= 0:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name_end} 应当大于 0')
		all_succeeded = False
	if end <= begin:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name_end} 应当大于 {field_name_begin}')
		all_succeeded = False
	
	return all_succeeded

def checkRatingClass(songlist_path: str, args: list[str], diffidx: int) -> bool:
	'''
	检查`songlist.difficulties[diffidx]`的`ratingClass`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	
	相关配置项
	- `allowedRatingClass`: `songlist`允许的`ratingClass`。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	rtclass, = args

	field_name = f'songlist.difficulties[{diffidx}].ratingClass'

	if type(rtclass) is not int:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 int')
		return False
	
	rtclass: int
	if rtclass not in AAFConfig.allowedRatingClass:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 应当为 {AAFConfig.allowedRatingClass} 中的一个')
		return False

	return True

def checkRating(songlist_path: str, args: list[str], diffidx: int) -> bool:
	'''
	检查`songlist.difficulties[diffidx]`的`rating`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	rating, = args

	field_name = f'songlist.difficulties[{diffidx}].rating'

	if type(rating) is not int:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 int')
		return False
	
	rating: int
	if rating < -1:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 应当大于等于 -1')
		return False

	return True

def checkRatingPlus(songlist_path: str, args: list[str], diffidx: int) -> bool:
	'''
	检查`songlist.difficulties[diffidx]`的`ratingPlus`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	rtplus, = args

	field_name = f'songlist.difficulties[{diffidx}].ratingPlus'

	if type(rtplus) is not bool:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 bool')
		return False

	if not rtplus:
		logger.setContext(songlist_path, getStepName()).warning(f'{field_name} 冗余')

	return True

def checkChartDesigner(songlist_path: str, args: list[str], diffidx: int) -> bool:
	'''
	检查`songlist.difficulties[diffidx]`的`chartDesigner`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	chart_designer, = args

	field_name = f'songlist.difficulties[{diffidx}].chartDesigner'

	if type(chart_designer) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 str')
		return False
	return True

def checkJacketDesigner(songlist_path: str, args: list[str], diffidx: int) -> bool:
	'''
	检查`songlist.difficulties[diffidx]`的`jacketDesigner`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	jacket_designer, = args

	field_name = f'songlist.difficulties[{diffidx}].jacketDesigner'

	if type(jacket_designer) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 str')
		return False
	return True

def checkJacketOverride(songlist_path: str, args: list[str], diffidx: int) -> bool:
	'''
	检查`songlist.difficulties[diffidx]`的`jacketOverride`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	jacket_override, = args

	field_name = f'songlist.difficulties[{diffidx}].jacketOverride'

	if type(jacket_override) is not bool:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 bool')
		return False
	
	if not jacket_override:
		logger.setContext(songlist_path, getStepName()).warning(f'{field_name} 冗余')

	return True

def checkAudioOverride(songlist_path: str, args: list[str], diffidx: int) -> bool:
	'''
	检查`songlist.difficulties[diffidx]`的`audioOverride`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	audio_override, = args

	field_name = f'songlist.difficulties[{diffidx}].audioOverride'

	if type(audio_override) is not bool:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型应当为 bool')
		return False
	
	if not audio_override:
		logger.setContext(songlist_path, getStepName()).warning(f'{field_name} 冗余')

	return True

def checkSingleDifficulty(songlist_path: str, difficulty, diffidx: int) -> bool:
	'''
	检查`songlist.difficulties[diffidx]`是否合法。

	备注
	- `songlist_path`仅用于错误日志记录。
	- 该函数不会检查对应的AFF文件是否存在。
	'''
	field_name = f'songlist.difficulties[{diffidx}]'
	all_succeeded = True

	if type(difficulty) is not dict:
		logger.setContext(songlist_path, getStepName()).error(f'{field_name} 的类型必须是 dict')
		return False
	
	verifiers = {
		'ratingClass': checkRatingClass,
		'rating': checkRating,
		'ratingPlus': checkRatingPlus,
		'chartDesigner': checkChartDesigner,
		'jacketDesigner': checkJacketDesigner,

		'jacketOverride': checkJacketOverride,
		'audioOverride': checkAudioOverride,

		'title_localized': checkTitleLocalized,
		'artist': checkArtist, # 暂不支持 artist_localized
		'bpm': checkBpm,
		'bpm_base': checkBpmBase,
		'bg': checkBg,
	}

	sfvs: list[SFV] = [
		SFV(['audioPreview', 'audioPreviewEnd'],
	  		verifier=lambda songlist_path, args: checkAudioPreviewInterval(songlist_path, args, diffidx=diffidx), optional=True
		)
	]

	for key, verifier in verifiers.items():
		optional = key not in ['ratingClass', 'rating', 'chartDesigner', 'jacketDesigner']
		sfvs.append(
			SFV([key], optional=optional,
				verifier=lambda songlist_path, args, v=verifier: v(songlist_path, args, diffidx=diffidx)
			)
		)
	
	for sfv in sfvs:
		all_exists = True
		fields = sfv.fields

		for field in fields:
			if AAFConfig.onlyDoStdSonglistCheck:
				if not sfv.std:
					continue
			
			if field not in difficulty:
				if not sfv.optional:
					logger.setContext(songlist_path, getStepName()).error(f'{field_name} 缺少键 "{field}"')
					all_succeeded = False
				all_exists = False

		if all_exists:
			try:
				if not sfv.verify(songlist_path, difficulty):
					all_succeeded = False
			except (KeyError, TypeError) as e:
				logger.setContext(songlist_path, getStepName()).error(f'检查 {field_name} 的 {", ".join(sfv.fields)} 字段时发生错误："{e}"')
				all_succeeded = False
	
	return all_succeeded

def checkDifficulties(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`difficulties`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	- 该函数**不会检查对应的AFF文件是否存在。**

	相关配置项
	- `allowedRatingClass`: `songlist`允许的`ratingClass`，用于检查`*args`和文件的合法性。
	'''
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	difficulties, = args

	if type(difficulties) is not list:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.difficulties 的类型必须是 list')
		return False

	difficulties: list
	succeeded = []

	for diffidx, difficulty in enumerate(difficulties):
		result = checkSingleDifficulty(songlist_path, difficulty, diffidx)
		succeeded.append(result)

	all_succeeded = all(succeeded)
	if not all_succeeded:
		return False

	all_diffs = set()
	activated_diffs = set()
	duplicated_diffs = set()
	invalid_diffs = set()
	
	for diff in difficulties:
		rtclass = diff['ratingClass']
		if rtclass not in AAFConfig.allowedRatingClass:
			invalid_diffs.add(rtclass)
			continue

		if rtclass in all_diffs:
			duplicated_diffs.add(rtclass)
		else:
			all_diffs.add(rtclass)

		if diff['rating'] != -1:
			activated_diffs.add(rtclass)
		
	if invalid_diffs:
		invalid_str = ', '.join(map(str, invalid_diffs))

	if duplicated_diffs:
		duplicated_str = ', '.join(map(str, duplicated_diffs))
		logger.setContext(songlist_path, getStepName()).error(f'songlist.difficulties 中 ratingClass {duplicated_str} 被重复声明')
		all_succeeded = False
	
	if not {0, 1, 2}.issubset(all_diffs):
		logger.setContext(songlist_path, getStepName()).error(f'songlist.difficulties 中没有完整包含 ratingClass 0, 1, 2')
		all_succeeded = False

	if 3 in all_diffs and 4 in all_diffs:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.difficulties 中不得同时出现 ratingClass 3, 4')
		all_succeeded = False

	return all_succeeded

def checkComment(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`_comment`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	- 该字段不是标准`songlist`的一部分。
	
	相关配置项
	- `songlistComment`: `songlist`要求的`_comment`。
	- `onlyDoStdSonglistCheck`: 启用时，该函数总是立即返回`True`，不执行任何检查。
	'''
	if AAFConfig.onlyDoStdSonglistCheck:
		return True
	
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	comment, = args

	if type(comment) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'songlist._comment 的类型应当为 str')
		return False
	
	comment: str
	if comment != AAFConfig.songlistComment:
		logger.setContext(songlist_path, getStepName()).error(f'songlist._comment 的值应当为 "{AAFConfig.songlistComment}"')
		return False
	
	return True

def checkJustKidding(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`just_kidding`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	- 该字段不是标准`songlist`的一部分。
	
	相关配置项
	- `onlyDoStdSonglistCheck`: 启用时，该函数总是立即返回`True`，不执行任何检查。
	'''
	if AAFConfig.onlyDoStdSonglistCheck:
		return True
	
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	just_kidding, = args

	if type(just_kidding) is not bool:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.just_kidding 的类型应当为 bool')
		return False
	
	return True

def checkEventInfo(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`event_info`字段是否合法。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	- 该字段不是标准`songlist`的一部分。
	
	相关配置项
	- `onlyDoStdSonglistCheck`: 启用时，该函数总是立即返回`True`，不执行任何检查。
	'''
	if AAFConfig.onlyDoStdSonglistCheck:
		return True
	
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	event_info, = args

	if type(event_info) is not dict:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.event_info 的类型应当为 dict')
		return False
	
	all_succeeded = True
	event_info: dict

	if 'is_bonus' not in event_info:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.event_info 缺少键 "is_bonus"')
		all_succeeded = False
	else:
		is_bonus = event_info['is_bonus']
		if type(is_bonus) is not bool:
			logger.setContext(songlist_path, getStepName()).error(f'songlist.event_info.is_bonus 的类型应当为 bool')
			all_succeeded = False
	
	if 'charters' not in event_info:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.event_info 缺少键 "charters"')
		all_succeeded = False
	else:
		charters = event_info['charters']
		if type(charters) is not list:
			logger.setContext(songlist_path, getStepName()).error(f'songlist.event_info.charters 的类型应当为 list')
			all_succeeded = False

		elif charters == []:
			logger.setContext(songlist_path, getStepName()).error(f'songlist.event_info.charters 不能为空')
			all_succeeded = False

		else:
			not_str_items = []
			for idx, charter in enumerate(charters):
				if type(charter) is not str:
					not_str_items.append(f'{idx}')
			
			if not_str_items:
				logger.setContext(songlist_path, getStepName()).error(f'songlist.event_info.charters[{", ".join(not_str_items)}] 的类型应当为 str')
				all_succeeded = False
	
	return all_succeeded

def checkDigest(songlist_path: str, songlist: dict, args: list[str]) -> bool:
	'''
	检查`songlist`的`digest`字段是否合法且正确。

	可能抛出
	- `TypeError`: `*args`个数不为1时。

	备注
	- `songlist_path`仅用于错误日志记录。
	- 该字段不是标准`songlist`的一部分。
	
	相关配置项
	- `onlyDoStdSonglistCheck`: 启用时，该函数总是立即返回`True`，不执行任何检查。
	'''
	if AAFConfig.onlyDoStdSonglistCheck:
		return True
	
	if len(args) != 1:
		raise TypeError(f'expected list of len = 1, got list of len = {len(args)}')

	digest, = args

	if type(digest) is not str:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.digest 的类型应当为 str')
		return False
	
	new_songlist = dict(songlist)
	del new_songlist['digest']
	dense_songlist = json.dumps(new_songlist, separators=[',', ':'], ensure_ascii=False)

	digest_expected = getDigest(dense_songlist)
	if digest_expected != digest:
		logger.setContext(songlist_path, getStepName()).error(f'songlist.digest 的值 {digest} 与预期的 {digest_expected} 不符')
		return False
	
	return True

def doesSideAndBgMatches(songlist_path: str, args: list[str]) -> bool:
	'''
	检查`songlist`的`side`和`bg`是否匹配。

	可能抛出
	- `TypeError`: `*args`个数不为2时。

	备注
	- 不检查`side`和`bg`有效性。
	- 对于非官方背景，该函数总是返回`True`。
	
	相关配置项
	- `songlistAllowedSides`: `songlist`允许的`side`。
	'''
	if len(args) != 2:
		raise TypeError(f'expected list of len = 2, got list of len = {len(args)}')

	side, bg = args
	if not isStandardBgs(bg):
		logger.setContext(songlist_path, getStepName()).info(f'songlist.bg: "{bg}" 不属于官方背景，无法判断是否与 songlist.side 匹配')
		return True
	
	if bg in AAFConfig.bgsSide1:
		if side != 1:
			logger.setContext(songlist_path, getStepName()).error(f'songlist.bg: "{bg}" 与 songlist.side: {side} 不匹配')
			return False
		return True
	else:
		if side == 1:
			logger.setContext(songlist_path, getStepName()).error(f'songlist.bg: "{bg}" 与 songlist.side: {side} 不匹配')
			return False

		if bg not in AAFConfig.get(f'bgsSide{side}', []):
			logger.setContext(songlist_path, getStepName()).info(f'songlist.bg: "{bg}" 与 songlist.side {side} 不完全匹配')
		return True