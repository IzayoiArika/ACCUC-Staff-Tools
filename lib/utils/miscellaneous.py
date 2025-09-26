import random
import inspect

def getStepName() -> str:
	'''
	返回调用此函数的函数名。
	'''
	current = inspect.currentframe()
	if current is None:
		return '?'

	previous = current.f_back
	return '?' if previous is None else previous.f_code.co_name

def clearLineAndMoveUp():
	'''
	在控制台中，清除当前行，并把光标移动至上一行。

	备注
	- 基于ANSI转义序列。
	'''
	print("\033[F\033[K", end='')

def isAllAscii(s: str) -> bool:
	'''
	检查给定字符串是否为纯ASCII字符串。
	'''
	return all(ord(ch) < 128 for ch in s)

def randomSplitArray(arr: list, base_size: int) -> list[list]:
	'''
	将给定数组的元素尽可能均匀地随机分配到数个小数组中。

	参数
	- `arr`: 待分配元素的数组。
	- `base_size`: 每组至多包含的元素数量；无法完全均匀分配时，部分组内实际元素数量比该值少1。

	返回值
	- `base_size`小于等于0时，返回`[]`；否则返回分配后的`list[list]`结果。
	'''
	base_size -= 1
	if base_size < 0:
		return []
	elif base_size == 0:
		return [ [i] for i in arr ]
	
	array_len = len(arr)
	count = array_len // base_size
	rest = array_len % count
	splitted = []

	random.shuffle(arr)

	begin = 0
	for i in range(count):
		part_size = base_size + (1 if i < rest else 0)
		end = begin + part_size
		part = arr[begin:end] if part_size > 0 else []
		splitted.append(part)
		begin = end
	
	random.shuffle(splitted)
	return splitted

_FN_MAPPING = {
	'\\': '＼',
	'/': '／',
	':': '：',
	'*': '＊',
	'?': '？',
	'"': '＂',
	'<': '＜',
	'>': '＞',
	'|': '｜',
	'[': '［',
	']': '］',
}

def toValidFileName(name: str) -> str:
	'''
	将给定字符串转化为合法的文件名。
	'''
	return ''.join([_FN_MAPPING.get(char, char) for char in name])

def getRatingClassName(rtclass: int, abbrev: bool=False) -> str:
	'''
	返回`ratingClass`对应的难度名称；非法时返回`None`。
	'''
	return ({
		0: 'PST',
		1: 'PRS',
		2: 'FTR',
		3: 'BYD',
		4: 'ETR'
	} if abbrev else {
		0: 'Past',
		1: 'Present',
		2: 'Future',
		3: 'Beyond',
		4: 'Eternal'
	}).get(rtclass)

def getDiffStr(diff: dict) -> str:
	'''
	根据给定的难度字典生成对应的难度字符串。
	'''
	rtclass = diff['ratingClass']
	rating = diff['rating']
	rtstr = str(rating) if rating else '?'
	rtplus = diff.get('ratingPlus', False)
	rtname = getRatingClassName(rtclass)
	return f'{rtname} {rtstr}{"+" if rtplus else ""}'