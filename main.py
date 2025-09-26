from lib.utils.config import *
from lib.utils.logging import logger
from lib.chartpack.clean import *
from lib.chartpack.unzip import *
from lib.chartpack.songlist.norm import *
from lib.chartpack.songlist.verif import *
from lib.chartpack.assets.pics import *
from lib.chartpack.assets.audio import *
from lib.chartpack.assets.aff.verif import *
from lib.chartpack.liveassign import *
from lib.chartpack.collect import *
from lib.answersheet.collect import *
from lib.guessletter import *
from lib.normtime import normalizeFileTime
from lib.debug import *

def _waitForNextStep(hint_str: str | None=None):
	hint_str = hint_str if hint_str is not None else '程序已暂停，等待用户确认进行下一步...'
	input(hint_str)
	clearLineAndMoveUp()
	return True

def main():
	logger.init()
	root_path = AAFConfig.rootPath

	steps = [
		# 前期准备
		cleanRootPath,
		buildFolderStructure,

		# 谱面压缩包校验、解压和规整化
		checkChartpackCompleteness,
		unpackChartpacks,
		batchRenameSonglists,
		verifySonglists,

		# 测试用步骤：写入随机的event_info
		writeRandomEventInfo,

		# 整理songlist和event_info
		promptIdUpdate,
		_waitForNextStep,
		createSongsFolders,
		normalizeSonglists,

		# 整理谱包所需游戏素材
		checkAndCopyAffs,
		checkAndResizeCovers,
		checkAndResizeBgs,
		checkAndCopyMusic,
		checkAndCopyHitsound,
		cutPreviewsClips,

		# 分配开盒编号、开盒场次
		assignLiveIdAndSession,

		# 整理谱面、谱师信息，导出答题卡样板
		tabulateAnswerSheet,

		# 整合谱包
		# 还没写的：分配奇异搞笑封面
		collectChartpacks,
		backupNormalCovers,
		assignFoolishCovers,

		# 处理开字母相关数据文件
		asciifyTitlesAndArtists,
		prepareGuessLetterDict,


		# 统一文件最后修改时间
		normalizeFileTime,

		# 打包
		compressChartpacks,

		# 开盒前自动化流程到此结束，下面是一些补充步骤
		# 整合文件夹内的谱面预览视频

		lambda: _waitForNextStep('程序已暂停，等待用户渲染谱面预览...'),
		collectRenderedVideos,

		# 还没写的：
		# 开盒分配展示
	]

	all_succeeded = True

	for step in steps:
		step_name = step.__name__

		try:
			if not step():
				print(f'{step_name} 执行出错。')
				all_succeeded = False
				break
			else:
				if step_name != _waitForNextStep.__name__:
					print(f'{step_name} 执行成功。')

		except Exception as e:
			exception_str = f'{step_name} 发生了意料之外的错误：{e}'
			logger.setContext(root_path, step_name).error(exception_str)
			print(exception_str)
			all_succeeded = False
			break
	
	if all_succeeded:
		print('已完成全部预设任务。')

if __name__ == '__main__':
	main()