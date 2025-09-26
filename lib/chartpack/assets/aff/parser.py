import os
from lib.utils.logging import logger
from lib.utils.miscellaneous import getStepName
from lib.chartpack.assets.aff.objects import *

def parseAffFrom(aff_path: str) -> Aff | None:
	'''
	读取AFF文件，尝试将其解析为AFF对象。

	参数
	- `aff_path`: 指定AFF文件路径
	
	返回值
	- `Aff`（成功）或`None`（失败）

	备注
	- 此函数**不会检查`arc`语句的特殊音频是否存在。**
	'''
	try:
		with open(aff_path, 'r', encoding='utf-8') as f:
			lines = f.readlines()
	except Exception as e:
		msg = f'读取文件时发生错误：{e}'
		logger.setContext(aff_path, getStepName()).error(msg)
		return None
	
	succeeded = True
	
	is_parsing_objs = False
	attributes = {}

	aff = Aff()
	current_tg = TimingGroup()

	for line_idx, line in enumerate(lines):
		ln = line_idx + 1
		line = line.strip()

		if line == '-':
			is_parsing_objs = True
			audio_offset_appeared = False
			for key in attributes.keys():
				if key == 'AudioOffset':
					audio_offset_appeared = True
					try:
						attributes[key] = int(attributes[key])
					except:
						msg = f'AudioOffset 非法: {attributes[key]}'
						logger.setContext(aff_path, getStepName()).error(msg)
						succeeded = False
				elif key == 'TimingPointDensityFactor':
					try:
						attributes[key] = float(attributes[key])
					except:
						msg = f'TimingPointDensityFactor 非法: {attributes[key]}'
						logger.setContext(aff_path, getStepName()).error(msg)
						succeeded = False
				else:
					msg = f'未知的文件头注解：{line}'
					logger.setContext(aff_path, getStepName()).info(msg)
					succeeded = False
			
			if not audio_offset_appeared:
				msg = f'缺少 AudioOffset'
				logger.setContext(aff_path, getStepName()).error(msg)
				succeeded = False

			aff.attributes = attributes
			continue
		
		if not is_parsing_objs:
			segments = line.split(':')
			if len(segments) != 2:
				msg = f'无法解析第 {ln} 行：{line}'
				logger.setContext(aff_path, getStepName()).error(msg)
				succeeded = False
				continue
			
			attributes[segments[0]] = segments[1]
			continue
		
		if line == '};':
			# timing group end
			aff.groups.append(current_tg)
			current_tg = TimingGroup()
			continue
		
		succeeded, args = parseTgHeadArgs(line)
		if succeeded:
			msg = current_tg.parse(args)
			current_tg.ln = ln

			if msg is not None:
				msg = f'无法将第 {ln} 行解析为 TimingGroup 头（{msg}）：{line}'
				logger.setContext(aff_path, getStepName()).error(msg)
				succeeded = False
			continue
		
		succeeded, core, args, bracket_args = parseAffStatementArgs(line)
		if not succeeded:
			msg = f'无法解析第 {ln} 行（{core}）：{line}'
			logger.setContext(aff_path, getStepName()).error(msg)
			succeeded = False
			continue

		if core == '':
			# tap
			if bracket_args == []:
				tap = Tap()
				tap_msg = tap.parse(args)

				if tap_msg is None:
					tap.ln = ln
					current_tg.append_note(tap)
					continue
				
				tap_float = TapFloat()
				tapf_msg = tap_float.parse(args)

				if tapf_msg is None:
					tap_float.ln = ln
					current_tg.append_note(tap_float)
					continue

			msg = f'无法将第 {ln} 行解析为 Tap（{tap_msg}）或TapFloat（{tapf_msg}）: {line}'
			logger.setContext(aff_path, getStepName()).error(msg)
			succeeded = False

		elif core == 'hold':
			if bracket_args == []:
				hold = Hold()
				hold_msg = hold.parse(args)

				if hold_msg is None:
					hold.ln = ln
					current_tg.append_note(hold)
					continue

				hold_float = HoldFloat()
				holf_msg = hold_float.parse(args)

				if holf_msg is None:
					hold_float.ln = ln
					current_tg.append_note(hold_float)
					continue

			msg = f'无法将第 {ln} 行解析为 Hold（{hold_msg}）或HoldFloat（{holf_msg}）: {line}'
			logger.setContext(aff_path, getStepName()).error(msg)
			succeeded = False
		
		elif core == 'arc':
			scaled_arctap = ScaledArctap()
			sat_msg = scaled_arctap.parse(args)

			if sat_msg is None:
				scaled_arctap.ln = ln
				current_tg.append_note(scaled_arctap)
				continue
			
			arc = Arc()
			arc_msg = arc.parse(args, bracket_args)
			if arc_msg is None:
				arc.ln = ln
				current_tg.append_note(arc)
				continue

			msg = f'无法将第 {ln} 行解析为 ScaledArctap（{sat_msg}）或Arc（{arc_msg}）: {line}'
			logger.setContext(aff_path, getStepName()).error(msg)
			succeeded = False
		
		elif core == 'camera':
			if bracket_args == []:
				camera = Camera()
				cam_msg = camera.parse(args)

				if cam_msg is None:
					camera.ln = ln
					current_tg.append_note(camera)
					continue

			msg = f'无法将第 {ln} 行解析为 Camera（{cam_msg}） {line}'
			logger.setContext(aff_path, getStepName()).error(msg)
			succeeded = False
		
		elif core == 'scenecontrol':
			if bracket_args == []:
				scenecontrol = Scenecontrol()
				sc_msg = scenecontrol.parse(args)

				if sc_msg is None:
					scenecontrol.ln = ln
					current_tg.append_note(scenecontrol)
					continue

			msg = f'无法将第 {ln} 行解析为 Scenecontrol（{sc_msg}）: {line}'
			logger.setContext(aff_path, getStepName()).error(msg)
			succeeded = False
		
		elif core == 'timing':
			if bracket_args == []:
				timing = Timing()
				timing_msg = timing.parse(args)

				if timing_msg is None:
					timing.ln = ln
					current_tg.append_note(timing)
					continue

			msg = f'无法将第 {ln} 行解析为 Timing（{timing_msg}）: {line}'
			logger.setContext(aff_path, getStepName()).error(msg)
			succeeded = False

		else:
			msg = f'无法解析第 {ln} 行: {line}'
			logger.setContext(aff_path, getStepName()).error(msg)
			succeeded = False

	return aff if succeeded else None

def parseAffStatementArgs(line: str) -> tuple[bool, str, list[str] | None, list[str] | None]:
	'''
	尝试将给定字符串解析为AFF事件参数列表。

	参数
	- `line`: 单行AFF语句
	
	返回值
	- `tuple[bool, str, list[str] | None, list[str] | None]`
	- `bool`: 解析是否成功
	- 成功时，其他参数的含义为：
	- `str`: AFF语句的核心参数
	- `list[str]`: 圆括号参数列表
	- `list[str]`: 方括号参数列表，通常是`Arc`的`Arctap`时间戳列表
	- 失败时，其他参数的含义为：
	- `str`: 失败原因
	- `None`: 占位
	- `None`: 占位
	'''

	line = line.strip()
	lparen, rparen = line.find('('), line.find(')')

	if lparen == -1 or rparen == -1 or lparen >= rparen:
		return (False, '圆括号不配对', None, None)
	
	coreparam = line[:lparen].strip()
	args = [ arg.strip() for arg in line[lparen + 1:rparen].split(',') if arg.strip() != '' ]

	if line[-1] != ';':
		return (False, '行末不为分号', None, None)
	
	rest = line[rparen + 1:-1].strip()
	bracket_args = []
	if rest == '':
		# 没有方括号参数列表，也没有冗余内容
		pass
	else:
		lbracket, rbracket = rest.find('['), rest.find(']')
		if lbracket != -1 and rbracket != -1 and lbracket < rbracket:
			# 有方括号参数列表
			bracket_args_raw = [ arg.strip() for arg in rest[1:-1].split(',') if arg.strip() != '' ]
			for arg in bracket_args_raw:
				arg_succeeded, arg_core, arg_args, arg_bracket_args = parseAffStatementArgs(arg + ';')
				if not arg_succeeded:
					return (False, f'方括号参数列表解析失败：{arg_core}', None, None)
				elif arg_core not in ['arctap', 'at']:
					return (False, f'未知的类型名 {arg_core}', None, None)
				elif len(arg_args) != 1:
					return (False, f'Arctap 括号内只应有 1 个参数', None, None)
				elif len(arg_bracket_args) != 0:
					return (False, '预期外的方括号参数列表', None, None)
				
				bracket_args.append(arg_args[0])
		else:
			# 方括号不匹配
			return (False, '方括号不配对', None, None)
	
	return (True, coreparam, args, bracket_args)

def parseTgHeadArgs(line: str) -> tuple[bool, list[str]]:
	'''
	尝试将给定字符串解析为TimingGroup头，并从中获取TimingGroup参数。

	依赖于 `parseAffStatementArgs`。

	参数
	- `line`: 单行AFF语句
	
	返回值
	- `tuple[bool, list[str]]`
	- `bool`: 解析是否成功
	- `list[str]`: 参数列表或失败原因
	'''

	line = line.strip()
	if line[-1] != '{':
		return (False, ['TimingGroup 头行摩不为左花括号'])
	
	line_s = line[:-1].strip() + ';'
	succeeded, core, args, bracket_args = parseAffStatementArgs(line_s)
	if not succeeded:
		return (False, [core])
	elif core != 'timinggroup':
		return (False, [f'什么是 {core} ?'])
	elif bracket_args != []:
		return (False, ['预期外的方括号参数列表'])
	
	tg_args = []
	if len(args) == 1:
		tg_args = [ arg.strip() for arg in args[0].split('_') ]
	return True, tg_args
