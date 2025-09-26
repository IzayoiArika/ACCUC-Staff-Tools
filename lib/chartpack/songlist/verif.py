import os
import json
from tqdm import tqdm
from lib.utils.config import *
from lib.utils.miscellaneous import getStepName
from lib.chartpack.songlist.utils import *

def batchRenameSonglists() -> bool:
	'''
	遍历其`unzipped`子文件夹的全部子文件夹，将其中的`songlist`文件统一重命名为无后缀的形式。

	返回值
	- `bool`，是否所有`songlist`均重命名成功。
	
	相关配置项
	- `strictSonglistMatch`: 严格匹配开关。启用时，文件名必须为`songlist`；否则可以为`songlist`+文件后缀名。
	- `allowedSonglistExts`: 仅启用严格匹配时生效。包含所有可被识别为`songlist`的文件后缀名。

	备注
	- 启用`strictSonglistMatch`时，由于前序步骤已确保所有文件夹中都仅有一个无后缀的`songlist`，因此本步骤冗余，不进行任何操作，总是立即返回`True`。
	'''
	if AAFConfig.strictSonglistMatch:
		return True
	
	all_succeeded = True

	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')

	entries = list(os.scandir(unzipped_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_file():
			continue

		basename, ext = os.path.splitext(entry.name)
		if basename == 'songlist' and ext in AAFConfig.allowedSonglistExts:
			entry_dirname = os.path.dirname(entry)
			target_path = os.path.join(entry_dirname, 'songlist')
			try:
				os.rename(entry, target_path)
			except OSError as e:
				logger.setContext(entry.path, getStepName()).error(f'重命名时发生错误：{e}')
				all_succeeded = False
	
	return all_succeeded

def verifySonglists() -> bool:
	'''
	遍历其`unzipped`子文件夹的全部子文件夹，校验其中的`songlist`是否合法。

	返回值
	- `bool`，是否所有`songlist`均合法。

	相关配置项
	- `onlyDoStdSonglistCheck`: 是否只检查标准`songlist`要求的内容。
	
	备注
	- 此函数并未支持全部标准`songlist`特性。
	'''
	unzipped_path = os.path.join(AAFConfig.rootPath, 'unzipped')
	all_succeeded = True

	entries = list(os.scandir(unzipped_path))
	for entry in tqdm(entries, desc=getStepName(), leave=False):
		if not entry.is_dir():
			continue
		
		songlist_path = os.path.join(entry, 'songlist')
		try:
			with open(songlist_path, 'r', encoding='utf-8') as f:
				songlist_raw = f.read().strip()
		except Exception as e:
			logger.setContext(songlist_path, getStepName()).error(f'打开文件时发生错误：{e}')
			all_succeeded = False
			continue

		try:
			songlist = json.loads(songlist_raw)
		except json.JSONDecodeError as e:
			logger.setContext(songlist_path, getStepName()).error(f'songlist 不为合法 JSON: {e}')
			all_succeeded = False
			continue

		if not AAFConfig.onlyDoStdSonglistCheck:
			indent_err_lines = findIndentationErrorLines(songlist_raw)
			if indent_err_lines:
				indent_err_str = ', '.join(map(str, indent_err_lines))
				logger.setContext(songlist_path, getStepName()).error(f'songlist 部分行不符合缩进要求；行号：{indent_err_str}')
				all_succeeded = False
				# 不 continue，因为内容不合规不影响解析，可以一次性报完
		
		sfvs: list[SFV] = [
			SFV(['id'], verifier=checkId),
			SFV(['title_localized'], verifier=checkTitleLocalized),
			SFV(['artist'], verifier=checkArtist), # 暂不支持 artist_localized
			SFV(['bpm'], verifier=checkBpm),
			SFV(['bpm_base'], verifier=checkBpmBase),
			SFV(['set'], verifier=checkSet),
			SFV(['purchase'], verifier=checkPurchase),
			SFV(['date'], verifier=checkDate),
			SFV(['version'], verifier=checkVersion),
			SFV(['side'], verifier=checkSide),
			SFV(['bg'], verifier=checkBg),
			SFV(['difficulties'], verifier=checkDifficulties),
			
			SFV(['audioPreview', 'audioPreviewEnd'], verifier=checkAudioPreviewInterval),
			SFV(['side', 'bg'], verifier=doesSideAndBgMatches),

			SFV(['_comment'], verifier=checkComment, std=False),
			SFV(['just_kidding'], verifier=checkJustKidding, std=False),
			SFV(['event_info'], verifier=checkEventInfo, std=False),
		]

		if 'digest' in songlist:
			checkDigestLambda = lambda path, songlist_path, args: checkDigest(path, songlist_path, songlist, args)
			sfvs.append(
				SFV(['digest'], verifier=checkDigestLambda, std=False)
			)
		else:
			if not AAFConfig.onlyDoStdSonglistCheck:
				logger.setContext(songlist_path, getStepName()).error(f'songlist 缺少键 "digest"')
				all_succeeded = False

		for sfv in sfvs:
			all_exists = True
			fields = sfv.fields

			for field in fields:
				if AAFConfig.onlyDoStdSonglistCheck:
					if not sfv.std:
						continue
				
				if field not in songlist:
					if not sfv.optional:
						logger.setContext(songlist_path, getStepName()).error(f'songlist 缺少键 "{field}"')
						all_succeeded = False
					all_exists = False

			if all_exists:
				try:
					if not sfv.verify(songlist_path, songlist):
						all_succeeded = False
				except (KeyError, TypeError) as e:
					logger.setContext(songlist_path, getStepName()).error(f'检查 songlist 的 {", ".join(sfv.fields)} 字段时发生错误："{e}"')
					all_succeeded = False
		
	return all_succeeded