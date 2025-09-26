class Aff:
	def __init__(self):
		self.attributes = {}
		self.groups: list[TimingGroup] = []
	
	@classmethod
	def load(cls, aff_path):
		'''
		从给定的路径读取AFF文件并解析为AFF对象。如果成功，返回解析得到的AFF对象，否则返回`None`。
		'''
		from lib.chartpack.assets.aff.parser import parseAffFrom
		return parseAffFrom(aff_path)

class TimingGroup:
	def __init__(self):
		self.events: list = []
		self.setargs(False, False, 0, 0)
		self.ln: int = -1
	
	def setargs(self, noinput: bool, fading_holds: bool, angle_x: int, angle_y: int):
		self.noinput: bool = noinput
		self.fading_holds: bool = fading_holds
		self.angle_x: int = angle_x
		self.angle_y: int = angle_y
	
	def append_note(self, note):
		self.events.append(note)

	def parse(self, args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`TimingGroup`参数，成功返回`None`，失败返回`str`原因。
		'''
		noinput = False
		fading_holds = False
		angle_x, angle_y = 0, 0

		for arg in args:
			if arg == 'noinput':
				noinput = True
			elif arg == 'fadingholds':
				fading_holds = True
			elif arg.startswith('anglex'):
				try:
					angle_x = int(arg[len('anglex'):])
					if angle_x < 0:
						return f'anglex 不能为负'
				except (ValueError, TypeError):
					return f'anglex 值非法'
			elif arg.startswith('angley'):
				try:
					angle_y = int(arg[len('angley'):])
					if angle_y < 0:
						return f'angley 不能为负'
				except (ValueError, TypeError):
					return f'angley 值非法'
			else:
				return f'无效的 TimingGroup 设置项：{arg}'

		self.setargs(noinput, fading_holds, angle_x, angle_y)
		return None

class Timing:
	def __init__(self):
		self.setargs(0, 100, 4)
		self.ln: int = -1

	def setargs(self, time: int, bpm: float, beat: float):
		self.time: int = time
		self.bpm: float = bpm
		self.beat: float = beat
	
	def parse(self, args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`Timing`参数，成功返回`None`，失败返回`str`原因。
		'''
		argc = len(args)
		if argc != 3:
			return f'参数个数不匹配（应传入 3 个，实际传入 {argc} 个）'
		
		try:
			time = int(args[0])
		except (ValueError, TypeError):
			return f'时间非法'
		if time < 0:
			return f'时间不能为负'
		
		try:
			bpm = float(args[1])
		except (ValueError, TypeError):
			return f'BPM非法'

		try:
			beat = float(args[2])
		except (ValueError, TypeError):
			return f'拍号非法'
		
		if bpm == 0 and beat == 0:
			return f'BPM和拍号不能同时为0'
		
		self.setargs(time, bpm, beat)
		return None

class Tap:
	def __init__(self):
		self.setargs(0, 1)
		self.ln: int = -1

	def setargs(self, time: int, lane: int):
		self.time: int = time
		self.lane: int = lane
	
	def parse(self, args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`Tap`参数，成功返回`None`，失败返回`str`原因。
		'''
		argc = len(args)
		if argc != 2:
			return f'参数个数不匹配（应传入 2 个，实际传入 {argc} 个）'
		
		try:
			time = int(args[0])
		except (ValueError, TypeError):
			return f'时间非法'
		if time < 0:
			return f'时间不能为负'
		
		try:
			lane = int(args[1])
		except (ValueError, TypeError):
			return f'轨道编号非法'
		if lane > 5 or lane < 0:
			return '轨道编号越界，必须为 0, 1, 2, 3, 4, 5 中的一个'
		
		self.setargs(time, lane)
		return None

class TapFloat:
	def __init__(self):
		self.setargs(0, 0.5)
		self.ln: int = -1
	
	def setargs(self, time: int, pos: float):
		self.time: int = time
		self.pos: float = pos
	
	def parse(self, args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`TapFloat`参数，成功返回`None`，失败返回`str`原因。
		'''
		argc = len(args)
		if argc != 2:
			return f'参数个数不匹配（应传入 2 个，实际传入 {argc} 个）'
		
		try:
			time = int(args[0])
		except (ValueError, TypeError):
			return '时间非法'
		if time < 0:
			return '时间不能为负'
		
		try:
			pos = float(args[1])
		except (ValueError, TypeError):
			return '坐标非法'
		
		self.setargs(time, pos)
		return None

class Hold:
	def __init__(self):
		self.setargs(0, 1000, 1)
		self.ln: int = -1

	def setargs(self, time: int, end_time: int, lane: int):
		self.time: int = time
		self.end_time: int = end_time
		self.lane: int = lane
	
	def parse(self, args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`Hold`参数，成功返回`None`，失败返回`str`原因。
		'''
		argc = len(args)
		if argc != 3:
			return f'参数个数不匹配（应传入 3 个，实际传入 {argc} 个）'
		
		try:
			time = int(args[0])
		except (ValueError, TypeError):
			return f'起始时间非法'
		if time < 0:
			return f'时间不能为负'
		
		try:
			end_time = int(args[1])
		except (ValueError, TypeError):
			return f'结束时间非法'
		if end_time <= time:
			return f'结束时间不能早于起始时间'

		try:
			lane = int(args[2])
		except (ValueError, TypeError):
			return f'轨道编号非法'
		if lane > 5 or lane < 0:
			return f'轨道编号越界，必须为 0, 1, 2, 3, 4, 5 中的一个'
		
		self.setargs(time, end_time, lane)
		return None

class HoldFloat:
	def __init__(self):
		self.setargs(0, 1000, 0.5)
		self.ln: int = -1

	def setargs(self, time: int, end_time: int, pos: float):
		self.time: int = time
		self.end_time: int = end_time
		self.pos: int = pos
	
	def parse(self, args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`HoldFloat`参数，成功返回`None`，失败返回`str`原因。
		'''
		argc = len(args)
		if argc != 3:
			return f'参数个数不匹配（应传入 3 个，实际传入 {argc} 个）'
		
		try:
			time = int(args[0])
		except (ValueError, TypeError):
			return '起始时间非法'
		if time < 0:
			return '时间不能为负'
		
		try:
			end_time = int(args[1])
		except (ValueError, TypeError):
			return '结束时间非法'
		if end_time <= time:
			return '结束时间不能早于起始时间'
		
		try:
			pos = float(args[2])
		except (ValueError, TypeError):
			return '坐标非法'
		
		self.setargs(time, end_time, pos)
		return None

class Arctap:
	def __init__(self):
		self.setargs(0)
		self.ln: int = -1
	
	def setargs(self, time):
		self.time = time

	def parse(self, args) -> str | None:
		'''
		尝试从参数列表解析`Arctap`参数，成功返回`None`，失败返回`str`原因。
		'''
		argc = len(args)
		if argc != 1:
			return f'参数个数不匹配（应传入 1 个，实际传入 {argc} 个）'

		try:
			time = int(args[0])
		except (ValueError, TypeError):
			return f'时间非法'
		if time < 0:
			return f'时间不能为负'
		
		self.setargs(time)
		return None

class Arc:
	def __init__(self):
		self.setargs(0, 1000, 0, 1, 's', 0, 1, 0, None, 'false', None, [])
		self.ln: int = -1

	def setargs(self, time: int, end_time: int,
				x_begin: float, x_end: float, easing: str, y_begin: float, y_end: float,
				color: int, hitsound: str | None, arc_type: str,
				smoothness: float | None, arctaps: list[Arctap]
		):
		self.time: int = time
		self.end_time: int = end_time
		self.x_begin: float = x_begin
		self.x_end: float = x_end
		self.easing: str = easing
		self.y_begin: float = y_begin
		self.y_end: float = y_end
		self.color: int = color
		self.hitsound: str | None = None if hitsound == 'none' else hitsound
		self.arc_type: str = arc_type
		self.smoothness: float | None = smoothness
		self.arctaps: list[Arctap] = arctaps

		if self.arctaps and self.arc_type == 'false':
			self.arc_type = 'true'
	
	def parse(self, args: list[str], bracket_args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`Arc`参数，成功返回`None`，失败返回`str`原因。

		注意该函数不检查hitsound是否存在。
		'''
		argc = len(args)
		if argc == 11:
			check_smoothness = True
		elif argc == 10:
			check_smoothness = False
		else:
			return f'参数个数不匹配（应传入 10 或 11 个，实际传入 {argc} 个）'

		try:
			time = int(args[0])
		except (ValueError, TypeError):
			return f'起始时间非法'
		if time < 0:
			return f'时间不能为负 '
		
		try:
			end_time = int(args[1])
		except (ValueError, TypeError):
			return f'结束时间非法'
		if end_time < time:
			return f'结束时间不能早于起始时间'

		try:
			x_begin = float(args[2])
		except (ValueError, TypeError):
			return '起始 X 坐标非法'
		
		try:
			x_end = float(args[3])
		except (ValueError, TypeError):
			return '结束 X 坐标非法'
		
		easing = args[4]
		if easing not in ['s', 'b', 'si', 'so', 'sisi', 'siso', 'sosi', 'soso']:
			return f'非法的缓动类型：{easing}'

		try:
			y_begin = float(args[5])
		except (ValueError, TypeError):
			return '起始 Y 坐标非法'
		
		try:
			y_end = float(args[6])
		except (ValueError, TypeError):
			return '结束 Y 坐标非法'
		
		if end_time == time and x_begin == x_end and y_begin == y_end:
			return f'Arc 没有长度'
		
		try:
			color = int(args[7])
		except (ValueError, TypeError):
			return '颜色非法'
		if color not in [0, 1, 2, 3]:
			return f'非法的颜色：{color}'
		
		hitsound = args[8].replace('_', '.')
		# 不检查存在性
		if hitsound == 'none':
			hitsound = None

		arc_type = args[9]
		if arc_type not in ['true', 'false', 'designant']:
			return f'非法的 Arc 类型：{arc_type}'
		
		if check_smoothness:
			try:
				smoothness = float(args[10])
			except (ValueError, TypeError):
				return f'平滑度非法'
			if smoothness < 1:
				return f'平滑度不能低于 1'
		else:
			smoothness = None
		
		arctaps = []
		for arg in bracket_args:
			arctap = Arctap()
			arctap.parse([arg])
			if arctap.time > end_time or arctap.time < time:
				return f'Arctap 超出 Arc 时间区间'
			arctaps.append(arctap)
		
		self.setargs(time, end_time, x_begin, x_end, easing, y_begin, y_end, color, hitsound, arc_type, smoothness, arctaps)
		return None

class ScaledArctap:
	def __init__(self):
		self.setargs(0, 0, 1, 0, None)
		self.ln: int = -1
	
	def setargs(self, time: int, x_left: float, x_right: float, y: float, hitsound: str | None):
		self.time: int = time
		self.x_left: float = x_left
		self.x_right: float = x_right
		self.y: float = y
		self.hitsound: str | None = None if hitsound == 'none' else hitsound
	
	def parse(self, args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`ScaledArctap`参数，成功返回`None`，失败返回`str`原因。
		
		由于游戏内借用`Arc`语句进行表记，这里也同样借用`Arc`类的`parse`函数来解析。
		'''
		arc = Arc()
		result = arc.parse(args, [])

		if result is None:
			if arc.time != arc.end_time:
				return '起止时间必须相同'
			if arc.color != 3:
				return '颜色必须为灰 (3)'
			if arc.arc_type != 'false':
				return 'Arc 类型必须为实 (false)'
			if arc.arctaps:
				return '不应含有 Arctap'
			
			self.setargs(arc.time, arc.x_begin, arc.x_end, arc.y_begin, arc.hitsound)
		else:
			return result

class Camera:
	def __init__(self):
		self.setargs(0, 0, 0, 0, 0, 0, 0, 's', 1000)
		self.ln: int = -1
	
	def setargs(self, time: int, x: float, y: float, z: float, x_rotate: float, y_rotate: float, z_rotate: float, easing: str, duration: int):
		self.time: int = time
		self.x: float = x
		self.y: float = y
		self.z: float = z
		self.x_rotate: float = x_rotate
		self.y_rotate: float = y_rotate
		self.z_rotate: float = z_rotate
		self.easing: str = easing
		self.duration: int = duration
	
	def parse(self, args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`Camera`参数，成功返回`None`，失败返回`str`原因。
		'''
		argc = len(args)
		if argc != 9:
			return f'参数个数不匹配（应传入 9 个，实际传入 {argc} 个）'
		
		try:
			time = int(args[0])
		except (ValueError, TypeError):
			return f'时间非法'
		if time < 0:
			return f'时间不能为负'
		
		try:
			x = float(args[1])
		except (ValueError, TypeError):
			return f'X 轴移动量非法'
		
		try:
			y = float(args[2])
		except (ValueError, TypeError):
			return f'Y 轴移动量非法'
		
		try:
			z = float(args[3])
		except (ValueError, TypeError):
			return f'Z 轴移动量非法'
		
		try:
			x_rotate = float(args[4])
		except (ValueError, TypeError):
			return f'绕 X 轴旋转角非法'

		try:
			y_rotate = float(args[5])
		except (ValueError, TypeError):
			return f'绕 Y 轴旋转角非法'

		try:
			z_rotate = float(args[6])
		except (ValueError, TypeError):
			return f'绕 Z 轴旋转角非法'

		easing = args[7]
		if easing not in ['l', 'qi', 'qo', 'reset']:
			return f'无效的缓动类型：{easing}'

		try:
			duration = int(args[8])
		except (ValueError, TypeError):
			return f'持续时间非法'
		if duration <= 0:
			return f'持续时间必须为正'
		
		self.setargs(time, x, y, z, x_rotate, y_rotate, z_rotate, easing, duration)
		return None

class Scenecontrol:
	def __init__(self):
		self.setargs(0, 'trackhide', None, None)
		self.ln: int = -1
	
	def setargs(self, time: int, sc_type: str, param1: float | None, param2: int | None):
		self.time: int = time
		self.sc_type: str = sc_type
		self.param1: float | None = param1
		self.param2: int | None = param2
	
	def parse(self, args: list[str]) -> str | None:
		'''
		尝试从参数列表解析`Scenecontrol`参数，成功返回`None`，失败返回`str`原因。
		'''
		argc = len(args)
		if argc == 2:
			try:
				time = int(args[0])
			except (ValueError, TypeError):
				return f'时间非法'
			
			sc_type = args[1]
			if sc_type not in ['trackhide', 'trackshow']:
				return f'未知的 Scenecontrol 类型：{sc_type}'
			
			param1 = param2 = None
			
		elif argc == 4:
			try:
				time = int(args[0])
			except (ValueError, TypeError):
				return f'时间非法'
			
			sc_type = args[1]
			if sc_type not in ['trackdisplay', 'redline', 'arcahvdistort', 'arcahvdebris', 'hidegroup', 'enwidencamera', 'enwidenlanes']:
				return f'未知的 Scenecontrol 类型：{sc_type}'

			try:
				param1 = float(args[2])
			except (ValueError, TypeError):
				return f'参数 1 非法'
			
			try:
				param2 = int(args[3])
			except (ValueError, TypeError):
				return f'参数 2 非法'
		else:
			return f'参数个数不匹配（应传入 2 或 4 个，实际传入 {argc} 个）'
		if time < 0:
			return False
		
		self.setargs(time, sc_type, param1, param2)
		return None