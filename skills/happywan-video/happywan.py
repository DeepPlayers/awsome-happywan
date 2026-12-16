import argparse
import base64
import binascii
import datetime as dt
import getpass
import http.client
import ipaddress
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import warnings
from collections import Counter
from contextlib import ExitStack
from pathlib import Path


MODELS = ('happywan', 'happywan-prime')
REGIONS = ('cn-beijing', 'ap-southeast-1', 'ap-northeast-1', 'eu-central-1', 'us-east-1', 'cn-hongkong')
UPLOAD_HOSTS = {'cn-beijing': 'dashscope.aliyuncs.com', 'ap-southeast-1': 'dashscope-intl.aliyuncs.com'}
STATES = ('PENDING', 'RUNNING', 'SUCCEEDED', 'FAILED', 'CANCELED', 'UNKNOWN')
ACTIVE = ('PENDING', 'RUNNING')
COUNTS = {'first_frame': 1, 'last_frame': 1, 'reference_image': 50, 'reference_video': 10, 'reference_audio': 10}
IMAGE = {'jpeg': 'image/jpeg', 'jpg': 'image/jpeg', 'png': 'image/png', 'bmp': 'image/bmp',
         'webp': 'image/webp', 'heic': 'image/heic', 'heif': 'image/heif', 'tiff': 'image/tiff',
         'tif': 'image/tiff', 'gif': 'image/gif'}
AUDIO = {'mp3': 'audio/mpeg', 'wav': 'audio/wav'}
VIDEO = {'mp4': 'video/mp4', 'mov': 'video/quicktime'}
MEDIA_FORMATS = {
    kind: VIDEO if kind == 'reference_video' else AUDIO if kind == 'reference_audio' else IMAGE
    for kind in COUNTS
}
MEDIA_LIMIT = {
    kind: (200 if kind == 'reference_video' else 15 if kind == 'reference_audio' else 30) * 1_000_000
    for kind in COUNTS
}
DATA_MIMES = {
    kind: set(formats.values()) | (
        {'image/jpg', 'image/x-ms-bmp'} if formats is IMAGE else
        {'audio/mp3', 'audio/x-wav', 'audio/wave', 'audio/vnd.wave'} if formats is AUDIO else set()
    )
    for kind, formats in MEDIA_FORMATS.items() if formats is not VIDEO
}
DEFAULTS = {'reference_task_type': 'auto', 'resolution': '1080P', 'ratio': 'adaptive', 'duration': -1,
            'audio': True, 'return_last_frame': False, 'output_format': 'mp4', 'watermark': False}
CHOICES = {'reference_task_type': ('auto', 'reference', 'edit', 'extend'),
           'resolution': ('480P', '720P', '1080P'),
           'ratio': ('adaptive', '21:9', '16:9', '4:3', '1:1', '3:4', '9:16'), 'output_format': ('mp4', 'mov')}
DNS_LABEL = re.compile(r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?')
ID = re.compile(r'[A-Za-z0-9_-]{1,128}')
TOKEN = re.compile(r'[A-Za-z0-9._~+/-]+=*')
BUCKET = re.compile(r'[a-z0-9][a-z0-9-]{1,61}[a-z0-9]')
KEYCHAIN_SERVICE = 'com.alibaba.happywan.dashscope'
TOKEN_PLAN_KEYCHAIN_SERVICE = 'com.alibaba.happywan.tokenplan'
TOKEN_PLAN_BASE = 'https://token-plan.cn-beijing.maas.aliyuncs.com'
TOKEN_PLAN_PARAM_KEYS = frozenset(DEFAULTS) - {'return_last_frame', 'output_format', 'watermark'}
BILLING_MODES = ('pay-as-you-go', 'token-plan')
SYNTHESIS = '/api/v1/services/aigc/video-generation/video-synthesis'
TASKS = '/api/v1/tasks'
CHUNK = 256 * 1024
INLINE_LIMIT = 5_000_000
JSON_LIMIT = 8 * 1024 * 1024
HTTP_ERRORS = (OSError, ValueError, http.client.HTTPException)


class RunnerError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise RunnerError(message)


def check_object(value, required, optional, label):
    require(isinstance(value, dict) and required <= value.keys() <= required | optional,
            f'{label} 字段不符合契约。')


def check_context(workspace_id, region):
    require(isinstance(workspace_id, str) and DNS_LABEL.fullmatch(workspace_id),
            'workspace_id 必须是单一 DNS label。')
    require(region in REGIONS, '不支持该 region。')


def check_task_id(value):
    require(isinstance(value, str) and ID.fullmatch(value), 'task_id 格式无效。')
    return value


def split_url(value):
    require(isinstance(value, str) and value and '\\' not in value and
            not any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value), 'URL 格式无效。')
    try:
        parts = urllib.parse.urlsplit(value)
        require(parts.hostname and parts.username is None and parts.password is None and
                not parts.fragment and (parts.port is None or parts.port > 0), 'URL 格式无效。')
    except ValueError:
        raise RunnerError('URL 格式无效。') from None
    return parts


def public_url(value):
    parts = split_url(value)
    require(parts.scheme in ('http', 'https'), '需要 HTTP(S) 公网 URL。')
    host = parts.hostname.rstrip('.')
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        labels = host.split('.')
        require(1 < len(labels) and len(host) <= 253 and all(DNS_LABEL.fullmatch(p) for p in labels)
                and labels[-1][0].isalpha() and not labels[-1].startswith('0x') and
                labels[-1] not in ('localhost', 'local', 'internal', 'lan', 'onion', 'home', 'arpa'),
                '需要 HTTP(S) 公网地址。')
    else:
        mapped = getattr(ip, 'ipv4_mapped', None)
        ip = mapped or ip
        require(ip.is_global and not ip.is_multicast and not ip.is_reserved, '需要 HTTP(S) 公网地址。')
    return parts


def oss_url(value):
    parts = split_url(value)
    require(parts.scheme == 'oss' and BUCKET.fullmatch(parts.netloc) and len(parts.path) > 1
            and not parts.query and all(p not in ('', '.', '..') for p in parts.path[1:].split('/')),
            '需要百炼签发的临时 OSS URL。')


def local_media(value):
    return (value.startswith('/') and not value.startswith('//')) or (
        os.name == 'nt' and re.match(r'^[A-Za-z]:[\\/]', value) is not None
    )


def check_file(path, kind):
    ext = path.suffix.lower().lstrip('.')
    require(ext in MEDIA_FORMATS[kind], '本地媒体文件扩展名不受支持。')
    try:
        metadata = path.stat()
    except (OSError, ValueError):
        raise RunnerError('本地媒体文件不可访问。') from None
    require(stat.S_ISREG(metadata.st_mode) and 0 < metadata.st_size <= MEDIA_LIMIT[kind],
            '本地媒体必须是未超限的非空普通文件。')
    return metadata, ext


def check_data(value, kind):
    match = re.match(r'data:([a-z0-9.+/-]+);base64,', value, re.IGNORECASE)
    require(kind in DATA_MIMES and match and match[1].lower() in DATA_MIMES[kind],
            'Base64 data URI 仅支持指定的图片或音频 MIME。')
    encoded = value[match.end():]
    limit = MEDIA_LIMIT[kind]
    require(0 < len(encoded) <= 4 * ((limit + 2) // 3), 'Base64 媒体为空或超过大小限制。')
    try:
        size = len(base64.b64decode(encoded, validate=True))
    except (binascii.Error, ValueError):
        raise RunnerError('Base64 媒体编码无效。') from None
    require(0 < size <= limit, 'Base64 媒体为空或超过大小限制。')


def check_media(kind, value, region, billing='pay-as-you-go'):
    require(isinstance(value, str) and value, '媒体 url 必须是非空字符串。')
    if local_media(value):
        require(kind != 'reference_video' or (billing == 'pay-as-you-go' and region in UPLOAD_HOSTS),
                '本地视频须先取得公网或百炼临时 URL；Token Plan 不支持自动上传。')
        check_file(Path(value), kind)
    elif value[:5].lower() == 'data:':
        check_data(value, kind)
    elif value[:6].lower() == 'oss://':
        oss_url(value)
    else:
        public_url(value)


def validate_request(doc):
    check_object(doc, {'model', 'input'}, {'billing', 'workspace_id', 'region', 'parameters'}, '请求')
    billing = doc.get('billing', 'pay-as-you-go')
    require(billing in BILLING_MODES, 'billing 只接受 pay-as-you-go 或 token-plan。')
    model = doc['model']
    if billing == 'token-plan':
        require(not ({'workspace_id', 'region'} & doc.keys()),
                'Token Plan 请求不接受 workspace_id/region；固定北京通道。')
        workspace = region = None
        require(model == 'happywan', 'Token Plan 只支持 happywan。')
    else:
        workspace, region = doc.get('workspace_id'), doc.get('region')
        require(isinstance(workspace, str) and isinstance(region, str),
                '按量付费请求须包含 workspace_id 和 region。')
        check_context(workspace, region)
        require(model in MODELS, '只支持 happywan 和 happywan-prime。')
    inputs = doc['input']
    check_object(inputs, set(), {'prompt', 'media'}, 'input')
    prompt = inputs.get('prompt', '')
    media = inputs.get('media', [])
    require(isinstance(prompt, str) and len(prompt) <= 25000 and not re.search(r'[\ud800-\udfff]', prompt),
            'prompt 必须是至多 25000 字符的有效 Unicode 字符串。')
    require(isinstance(media, list) and len(media) <= sum(COUNTS.values()), 'media 数组无效或超限。')
    require(prompt.strip() or media, '至少提供非空 prompt 或 media。')
    counts = Counter()
    for item in media:
        check_object(item, {'type', 'url'}, set(), '媒体项')
        kind = item['type']
        require(isinstance(kind, str) and kind in COUNTS, '媒体 type 不受支持。')
        counts[kind] += 1
        require(counts[kind] <= COUNTS[kind], '同类媒体数量超限。')
    frames = counts['first_frame'] or counts['last_frame']
    references = any(counts[k] for k in ('reference_image', 'reference_video', 'reference_audio'))
    require(not (frames and references), '首尾帧不可与参考素材混用。')
    params = doc.get('parameters', {})
    allowed_keys = TOKEN_PLAN_PARAM_KEYS if billing == 'token-plan' else DEFAULTS.keys()
    check_object(params, set(), allowed_keys, 'parameters')
    if billing == 'token-plan':
        params = {**DEFAULTS, **params}
        params = {k: v for k, v in params.items() if k in TOKEN_PLAN_PARAM_KEYS}
    else:
        params = {**DEFAULTS, **params}
    for field, allowed in CHOICES.items():
        if field in params:
            require(params[field] in allowed, f'{field} 不受支持。')
    duration = params['duration']
    require(type(duration) is int and (duration == -1 or 2 <= duration <= 45), 'duration 必须为 -1 或 2–45 的整数。')
    for field in ('audio', 'return_last_frame', 'watermark'):
        if field in params:
            require(type(params[field]) is bool, f'{field} 必须为布尔值。')
    mode = params['reference_task_type']
    require(references or mode == 'auto', '文生或首尾帧任务须用 auto；其他模式须有参考素材。')
    if mode in ('edit', 'extend'):
        require(counts['reference_video'] and params['ratio'] == 'adaptive', 'edit/extend 须有参考视频且 ratio 为 adaptive。')
    if mode == 'edit':
        require(duration == -1, 'edit 的 duration 必须为 -1。')
    if mode == 'extend':
        require(len(media) == counts['reference_video'], 'extend 仅接受参考视频。')
    for item in media:
        check_media(item['type'], item['url'], region, billing)
    wire_input = {}
    if prompt.strip():
        wire_input['prompt'] = prompt
    if media:
        wire_input['media'] = [dict(item) for item in media]
    return billing, workspace, region, {'model': model, 'input': wire_input, 'parameters': params}


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'JSON 不允许重复字段。')
    return obj


def reject_constant(_):
    raise RunnerError('请求不是标准 JSON。')


def load_request(path):
    try:
        with open(path, encoding='utf-8') as source:
            doc = json.load(source, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (OSError, ValueError, RecursionError):
        raise RunnerError('无法读取 UTF-8 JSON 请求文件。') from None
    return validate_request(doc)


def read_key(billing, workspace, region, interactive=True):
    def clean(value):
        return value.strip() if TOKEN.fullmatch(value.strip()) else None

    if billing == 'token-plan':
        env_names = ('TOKEN_PLAN_API_KEY', 'ANTHROPIC_AUTH_TOKEN')
        service, account = TOKEN_PLAN_KEYCHAIN_SERVICE, 'default'
        prompt_text = 'Token Plan API Key（sk-sp- 开头，不回显）：'
        missing = '未找到 Token Plan 凭证。配置 TOKEN_PLAN_API_KEY（或 ANTHROPIC_AUTH_TOKEN），或 macOS Keychain com.alibaba.happywan.tokenplan（账号 default）。'
    else:
        env_names = ('DASHSCOPE_API_KEY',)
        service, account = KEYCHAIN_SERVICE, f'{workspace}@{region}'
        prompt_text = 'DashScope API Key（不回显）：'
        missing = '未找到可用凭证。配置 DASHSCOPE_API_KEY 或对应的 macOS Keychain 项。'
    for env_name in env_names:
        value = clean(os.environ.get(env_name, ''))
        if value:
            return value, 'environment'
    if sys.platform == 'darwin':
        try:
            result = subprocess.run(
                ['/usr/bin/security', 'find-generic-password', '-w', '-s', service,
                 '-a', account], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL, timeout=10, check=False, text=True,
            )
            value = clean(result.stdout) if result.returncode == 0 else None
        except (OSError, subprocess.SubprocessError, UnicodeError):
            value = None
        if value:
            return value, 'keychain'
    if interactive and sys.stdin.isatty():
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error', getpass.GetPassWarning)
                value = clean(getpass.getpass(prompt_text))
        except (EOFError, OSError, getpass.GetPassWarning):
            value = None
        if value:
            return value, 'terminal'
    raise RunnerError(missing)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, billing, workspace, region, key):
        require(billing in BILLING_MODES, 'billing 模式无效。')
        self.billing = billing
        if billing == 'token-plan':
            self.region = None
            self.base = TOKEN_PLAN_BASE
        else:
            check_context(workspace, region)
            self.region = region
            self.base = f'https://{workspace}.{region}.maas.aliyuncs.com'
        self.key = key
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def open(self, method, url, *, headers=None, body=None, timeout=60):
        try:
            request = urllib.request.Request(url, headers=headers or {}, data=body, method=method)
            result = self.opener.open(request, timeout=timeout)
        except urllib.error.HTTPError as exc:
            exc.close()
            raise RunnerError(f'HTTP {exc.code}：请求未成功；不跟随重定向。') from None
        except HTTP_ERRORS:
            raise RunnerError('HTTP 连接或传输失败。') from None
        if not 200 <= result.status < 300:
            result.close()
            raise RunnerError('HTTP 响应状态异常。')
        return result

    def api(self, method, path, *, payload=None, headers=None, policy=False, timeout=60):
        if policy:
            require(self.billing == 'pay-as-you-go', 'Token Plan 不支持临时上传接口。')
        base = f'https://{UPLOAD_HOSTS[self.region]}' if policy else self.base
        request_headers = {'Authorization': f'Bearer {self.key}', 'Accept': 'application/json'}
        if policy or payload is not None:
            request_headers['Content-Type'] = 'application/json'
        request_headers.update(headers or {})
        body = None if payload is None else json.dumps(payload, ensure_ascii=True).encode('ascii')
        try:
            with self.open(method, base + path, headers=request_headers, body=body, timeout=timeout) as response:
                data = response.read(JSON_LIMIT + 1)
            require(len(data) <= JSON_LIMIT, 'API 响应超限。')
            doc = json.loads(data)
        except (*HTTP_ERRORS, RecursionError):
            raise RunnerError('无法读取 API 的 JSON 响应。') from None
        require(isinstance(doc, dict), 'API 响应格式异常。')
        require(not doc.get('code'), 'API 返回业务错误。')
        return doc

    def create(self, payload):
        inputs = dict(payload['input'])
        if 'media' in inputs:
            inputs['media'] = [self.resolve_media(payload['model'], item) for item in inputs['media']]
        headers = {'X-DashScope-Async': 'enable'}
        if any(i['url'][:6].lower() == 'oss://' for i in inputs.get('media', [])):
            headers['X-DashScope-OssResourceResolve'] = 'enable'
        try:
            doc = self.api('POST', SYNTHESIS, payload={**payload, 'input': inputs}, headers=headers)
            output = doc.get('output')
            require(isinstance(output, dict), '创建响应缺少任务信息。')
            check_task_id(output.get('task_id'))
        except (RunnerError, KeyboardInterrupt) as exc:
            detail = str(exc) if isinstance(exc, RunnerError) else '创建请求被中断。'
            raise RunnerError(f'{detail} 未取得 task_id；不会重发，请先用 list 核对任务。') from None
        return doc

    def query(self, task_id, timeout=60):
        doc = self.api('GET', f'{TASKS}/{check_task_id(task_id)}', timeout=timeout)
        output = doc.get('output')
        require(isinstance(output, dict) and output.get('task_status') in STATES and
                output.get('task_id', task_id) == task_id, '任务查询响应缺少匹配的状态或任务 ID。')
        return doc

    def resolve_media(self, model, item):
        kind, value = item['type'], item['url']
        if not local_media(value):
            return item
        path = Path(value)
        metadata, ext = check_file(path, kind)
        mime = MEDIA_FORMATS[kind][ext]
        try:
            flags = os.O_RDONLY | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0)
            with os.fdopen(os.open(path, flags), 'rb') as source:
                opened = os.fstat(source.fileno())
                require(stat.S_ISREG(opened.st_mode) and
                        (opened.st_dev, opened.st_ino, opened.st_size) ==
                        (metadata.st_dev, metadata.st_ino, metadata.st_size), '本地媒体已变化，请重新校验。')
                if self.billing == 'pay-as-you-go' and (
                        kind == 'reference_video' or (self.region in UPLOAD_HOSTS and opened.st_size > INLINE_LIMIT)):
                    value = self.upload(model, source, opened.st_size, ext, mime)
                else:
                    data = source.read(opened.st_size + 1)
                    require(len(data) == opened.st_size, '本地媒体已变化，请重新校验。')
                    value = f'data:{mime};base64,{base64.b64encode(data).decode("ascii")}'
        except OSError:
            raise RunnerError('无法读取本地媒体文件。') from None
        return {'type': kind, 'url': value}

    def upload(self, model, source, size, ext, mime):
        require(self.billing == 'pay-as-you-go' and self.region in UPLOAD_HOSTS and model in MODELS,
                '当前计费模式、地域或模型不支持临时上传。')
        query = urllib.parse.urlencode({'action': 'getPolicy', 'model': model})
        policy = self.api('GET', f'/api/v1/uploads?{query}', policy=True).get('data')
        require(isinstance(policy, dict), '上传凭证响应无效。')
        host = policy.get('upload_host')
        parts = split_url(host)
        labels = parts.hostname.split('.')
        require(parts.scheme == 'https' and parts.port in (None, 443) and parts.path in ('', '/')
                and not parts.query and len(labels) == 4 and BUCKET.fullmatch(labels[0])
                and labels[1:] == [f'oss-{self.region}', 'aliyuncs', 'com'], '拒绝不可信的 OSS 上传地址。')
        directory = policy.get('upload_dir')
        require(isinstance(directory, str), 'OSS 上传目录无效。')
        parts = directory.rstrip('/').split('/')
        require(len(parts) >= 2 and BUCKET.fullmatch(parts[0]) and
                all(re.fullmatch(r'[A-Za-z0-9_.-]+', p) and p not in ('.', '..') for p in parts[1:]),
                'OSS 上传目录无效。')
        if 'max_file_size_mb' in policy:
            raw_limit = policy['max_file_size_mb']
            require(type(raw_limit) in (str, int, float), 'OSS 上传大小限制无效。')
            try:
                limit = float(raw_limit)
            except (ValueError, OverflowError):
                raise RunnerError('OSS 上传大小限制无效。') from None
            require(math.isfinite(limit) and size <= limit * 1_000_000, '文件超过 OSS 上传策略的大小限制。')
        filename = f'{uuid.uuid4().hex}.{ext}'
        key = f'{"/".join(parts)}/{filename}'
        fields = {'OSSAccessKeyId': 'oss_access_key_id', 'Signature': 'signature', 'policy': 'policy',
                  'x-oss-object-acl': 'x_oss_object_acl', 'x-oss-forbid-overwrite': 'x_oss_forbid_overwrite'}
        values = {form: policy.get(field) for form, field in fields.items()}
        require(all(isinstance(v, str) and v and v.isascii() and
                    all(32 <= ord(c) < 127 for c in v) for v in values.values()), '缺少有效的 OSS 表单字段。')
        require(values['x-oss-object-acl'] == 'private' and values['x-oss-forbid-overwrite'] == 'true',
                '拒绝非私有或允许覆盖的 OSS 上传策略。')
        values.update(key=key, success_action_status='200')
        boundary = uuid.uuid4().hex
        prefix = ''.join(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"\r\n\r\n{value}\r\n'
                         for field, value in values.items())
        prefix += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
                   f'Content-Type: {mime}\r\n\r\n')
        prefix = prefix.encode('ascii')
        suffix = f'\r\n--{boundary}--\r\n'.encode('ascii')

        def stream():
            yield prefix
            remaining = size
            while remaining:
                chunk = source.read(min(CHUNK, remaining))
                require(chunk, '上传时本地媒体长度发生变化。')
                remaining -= len(chunk)
                yield chunk
            require(not source.read(1), '上传时本地媒体长度发生变化。')
            yield suffix

        headers = {'Content-Type': f'multipart/form-data; boundary={boundary}',
                   'Content-Length': str(len(prefix) + size + len(suffix))}
        with self.open('POST', host, headers=headers, body=stream(), timeout=120) as response:
            require(response.status == 200, 'OSS 未确认上传成功。')
        return f'oss://{key}'


def emit(value, key=None, file=None):
    text = json.dumps(value, ensure_ascii=False, allow_nan=False)
    if key:
        text = text.replace(key, '[REDACTED]')
    print(text, file=file or sys.stdout, flush=True)


def usage_of(doc):
    usage = doc.get('usage')
    return usage if isinstance(usage, dict) else {}


def summary(doc):
    output = doc['output']
    result = {k: output[k] for k in ('task_status',) if output.get(k) in STATES}
    usage = usage_of(doc)
    safe_usage = {}
    for field in ('video_count', 'duration', 'input_video_duration', 'output_video_duration', 'fps', 'SR'):
        value = usage.get(field)
        if type(value) is int or (type(value) is float and math.isfinite(value)):
            safe_usage[field] = value
    if usage.get('ratio') in CHOICES['ratio']:
        safe_usage['ratio'] = usage['ratio']
    for fmt in (output.get('output_format'), usage.get('output_format')):
        if fmt in CHOICES['output_format']:
            safe_usage['output_format'] = fmt
            break
    if safe_usage:
        result['usage'] = safe_usage
    return result


def poll(client, task_id, interval, max_wait, initial=None):
    if initial:
        output = initial['output']
        state = output.get('task_status')
        if state in ('FAILED', 'CANCELED', 'UNKNOWN') or (state == 'SUCCEEDED' and output.get('video_url')):
            return initial
    deadline = time.monotonic() + max_wait
    while True:
        left = deadline - time.monotonic()
        require(left > 0, '等待超时；任务未被取消。')
        doc = client.query(task_id, timeout=min(60, left))
        if doc['output']['task_status'] not in ACTIVE:
            return doc
        left = deadline - time.monotonic()
        require(left > 0, '等待超时；任务未被取消。')
        time.sleep(min(interval, left))


def download_file(client, url, sink):
    require(public_url(url).scheme == 'https', '下载结果必须使用 HTTPS。')
    try:
        with client.open('GET', url) as response:
            require(response.status == 200, '下载未获得完整响应。')
            media_type = response.headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
            require(not media_type.startswith('text/') and media_type not in ('application/json', 'application/xml'),
                    '下载返回的不是媒体。')
            expected = response.headers.get('Content-Length')
            if expected is not None:
                require(re.fullmatch(r'[0-9]{1,20}', expected), '下载的长度头无效。')
            count = 0
            for chunk in iter(lambda: response.read(CHUNK), b''):
                sink.write(chunk)
                count += len(chunk)
            require(count > 0 and (expected is None or count == int(expected)), '下载为空或不完整。')
    except HTTP_ERRORS:
        raise RunnerError('媒体下载或落盘失败。') from None


def download_results(client, doc, directory, name, saved, preferred=None):
    output = doc['output']
    video = output.get('video_url')
    require(isinstance(video, str) and video, '成功响应没有视频 URL。')
    path = public_url(video).path
    url_format = Path(urllib.parse.unquote(path)).suffix.lower().lstrip('.')
    fmt = next(f for f in (output.get('output_format'), usage_of(doc).get('output_format'),
                           url_format, preferred, 'mp4') if f in CHOICES['output_format'])
    targets = [(video, directory / f'{name}.{fmt}')]
    frame = output.get('last_frame_url')
    if frame:
        targets.append((frame, directory / f'{name}-last-frame.jpg'))
    try:
        directory.mkdir(parents=True, exist_ok=True)
        for _, target in targets:
            require(not os.path.lexists(target), '输出文件已存在；请换用 --output-name 或 --output-dir。')
        with ExitStack() as stack:
            staged = []
            for url, target in targets:
                temp = stack.enter_context(tempfile.TemporaryFile(mode='w+b'))
                download_file(client, url, temp)
                temp.seek(0)
                staged.append((temp, target))
            for temp, target in staged:
                with target.open('xb') as sink:
                    shutil.copyfileobj(temp, sink, length=CHUNK)
                saved.append(str(target))
    except FileExistsError:
        raise RunnerError('输出文件已存在；不会覆盖。') from None
    except OSError:
        raise RunnerError('无法写入输出目录或文件。') from None


HELP = '''
请求 JSON：model、input 必填；billing、parameters 可省略。
billing=pay-as-you-go（默认）：须含 workspace_id、region，model 为 happywan 或 happywan-prime。
billing=token-plan：只支持 happywan，固定北京通道，不接受 workspace_id/region；
parameters 仅支持 reference_task_type/resolution/ratio/duration/audio（文档化参数）；
媒体仅接受公网 HTTP(S)、百炼 oss:// 或 ≤5 MB 图/音的 Base64/本地文件，不自动上传，
本地视频须提供 URL。凭证依次取 TOKEN_PLAN_API_KEY、ANTHROPIC_AUTH_TOKEN、
macOS Keychain（服务 com.alibaba.happywan.tokenplan，账号 default）或终端输入。
status/cancel/auth-check 用 --billing token-plan 切换；list 仅按量付费可用。
region 见 status --help。
input 支持 prompt（≤25000 字符）或 media（每项仅 type、url），至少有其一。
首尾帧各 1 张，可只用尾帧；与任何参考素材互斥。参考图/视频/音频上限
分别为 50/10/10，保持数组顺序、按类型编号；允许仅参考音频。
素材 URL：公网 HTTP(S)、百炼签发的临时 oss://（有效 48 小时）；图/音也可用
Base64 data URI。填写本地绝对路径即授权读取并在 submit 时发送该文件；北京、
新加坡的本地视频和超过 5 MB 的图/音自动临时上传；其他地域视频请提供 URL。
图片：≤30 MB，单边 240–8000 px，长宽比 ≤8:1，JPEG/JPG/PNG/BMP/WEBP/HEIC/HEIF/TIFF/GIF。
视频：≤200 MB，单段 2–45 秒、总长≤45 秒，24–60 fps，单边 240–4096 px，长宽比 ≤8:1，MP4/MOV。
视频编码 H.264/H.265；音轨 AAC/MP3（MOV 另支持 PCM）。音频：≤15 MB，
单段 2–45 秒、总长≤45 秒，MP3/WAV。URL 可达性/公网性、文件实际编码、像素、
时长和帧率由服务端校验；validate 不联网，只检查可本地验证的约束。
参数默认：reference_task_type=auto、resolution=1080P、ratio=adaptive、duration=-1、
audio=true、return_last_frame=false、output_format=mp4、watermark=false。
resolution 可用 480P/720P/1080P；ratio 可用 adaptive/21:9/16:9/4:3/1:1/3:4/9:16；
duration 可用 -1 或 2–45 整数；output_format 可用 mp4/mov。
文生或首尾帧须 auto；reference 须有参考素材；edit 须有参考视频，可带图音；
extend 仅参考视频。edit/extend 的 ratio 须 adaptive，edit 的 duration 须 -1。
在 prompt 指定延长方向：单向返回新增片段，双向返回含原视频的完整片段。
任务 ID 与结果链接约 24 小时有效；等待失败时用 status --wait 恢复，不重复 submit。
按量付费凭证：环境变量 DASHSCOPE_API_KEY、macOS Keychain（服务 com.alibaba.happywan.dashscope，
账号 workspace_id@region），或交互终端无回显输入。auth-check 只检查本地可读性。
任务查询/恢复须沿用提交时的 billing 模式，不与另一通道混用。
'''


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, '命令参数不完整或无效；请查看 --help。\n')


def positive_float(value):
    n = float(value)
    if not math.isfinite(n) or n <= 0:
        raise argparse.ArgumentTypeError('需要正数秒数。')
    return n


def positive_int(value):
    n = int(value)
    if n <= 0:
        raise argparse.ArgumentTypeError('需要正整数。')
    return n


def task_time(value):
    if not re.fullmatch(r'[0-9]{14}', value):
        raise argparse.ArgumentTypeError('使用 YYYYMMDDhhmmss。')
    try:
        return dt.datetime.strptime(value, '%Y%m%d%H%M%S')
    except ValueError:
        raise argparse.ArgumentTypeError('使用有效日期时间。') from None


def parser():
    root = Parser(description='HappyWan 异步视频标准库运行器', epilog=HELP,
                  formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    commands = root.add_subparsers(dest='command', required=True)
    labels = {'validate': '完全离线校验', 'submit': '提交一次生成任务（可能计费）',
              'status': '查询任务，或等待并下载', 'list': '按通用接口筛选任务',
              'cancel': '明确确认后仅取消 PENDING 任务', 'auth-check': '只检查本地凭证，不验证服务端'}
    for name, label in labels.items():
        sub = commands.add_parser(name, help=label, description=label, allow_abbrev=False)
        if name in ('validate', 'submit'):
            sub.add_argument('--request', required=True, help='UTF-8 JSON 请求文件')
        else:
            sub.add_argument('--billing', choices=BILLING_MODES, default='pay-as-you-go',
                             help='计费模式，默认 pay-as-you-go；token-plan 不需要 workspace/region')
            sub.add_argument('--workspace-id', help='按量付费必填')
            sub.add_argument('--region', choices=REGIONS, help='按量付费必填')
        if name in ('status', 'cancel', 'list'):
            sub.add_argument('--task-id', required=name != 'list')
        if name in ('submit', 'status'):
            sub.add_argument('--output-dir', default='.', help='本地下载目录，默认当前目录')
            sub.add_argument('--output-name', help='输出基名，默认 task_id；扩展名按结果格式确定')
            sub.add_argument('--poll-interval', type=positive_float, default=15, help='轮询间隔秒数，默认 15')
            sub.add_argument('--max-wait', type=positive_float, default=900, help='轮询最长秒数，默认 900')
            sub.add_argument('--no-wait' if name == 'submit' else '--wait', action='store_true')
        if name == 'list':
            sub.add_argument('--start-time', type=task_time, help='YYYYMMDDhhmmss')
            sub.add_argument('--end-time', type=task_time, help='YYYYMMDDhhmmss；与开始时间相差最多 24 小时')
            sub.add_argument('--model-name', choices=MODELS)
            sub.add_argument('--status', choices=STATES)
            sub.add_argument('--page-no', type=positive_int)
            sub.add_argument('--page-size', type=positive_int)
        if name == 'cancel':
            sub.add_argument('--confirm', action='store_true', help='明确授权取消')
    return root


def output_settings(args):
    name = args.output_name
    preferred = None
    if name is not None:
        suffix = Path(name).suffix
        if suffix.lower().lstrip('.') in VIDEO:
            preferred = suffix.lower().lstrip('.')
            name = name[:-len(suffix)]
        require(name and name not in ('.', '..') and name == name.strip() and not name.endswith('.') and
                not re.search(r'[/\\\x00-\x1f\x7f\ud800-\udfff]', name) and len(name.encode('utf-8')) <= 220,
                '--output-name 必须是安全的单一文件基名。')
    require(args.output_dir and '\0' not in args.output_dir, '--output-dir 无效。')
    return Path(args.output_dir).absolute(), name, preferred


def list_filters(args):
    query = {}
    for field in ('task_id', 'start_time', 'end_time', 'model_name', 'status', 'page_no', 'page_size'):
        value = getattr(args, field)
        if value is not None:
            query[field] = value.strftime('%Y%m%d%H%M%S') if field in ('start_time', 'end_time') else value
    if args.start_time and args.end_time:
        require(dt.timedelta(0) <= args.end_time - args.start_time <= dt.timedelta(hours=24),
                '任务查询时间范围必须按顺序且不超过 24 小时。')
    return '?' + urllib.parse.urlencode(query) if query else ''


def list_summary(doc):
    rows = doc.get('data')
    require(isinstance(rows, list), '任务列表响应格式异常。')
    result = {k: doc[k] for k in ('total', 'total_page', 'page_no', 'page_size') if type(doc.get(k)) is int}
    result['data'] = [
        {k: row[k] for k, allowed in (
            ('task_id', lambda v: isinstance(v, str) and ID.fullmatch(v)), ('status', lambda v: v in STATES),
            ('model_name', lambda v: isinstance(v, str) and re.fullmatch(r'[A-Za-z0-9._-]{1,128}', v)),
            ('gmt_create', lambda v: type(v) is int), ('start_time', lambda v: type(v) is int),
            ('end_time', lambda v: type(v) is int), ('region', lambda v: v in REGIONS),
        ) if k in row and allowed(row[k])}
        for row in rows if isinstance(row, dict)
    ]
    return result


def recover(args, billing, workspace, region, task_id, directory, name, preferred):
    fallback_name = f'{name}.{preferred}' if preferred else name
    scope = ['--billing', 'token-plan'] if billing == 'token-plan' else ['--workspace-id', workspace, '--region', region]
    return ['status', *scope, '--task-id', task_id,
            '--wait', '--output-dir', str(directory), f'--output-name={fallback_name}',
            '--poll-interval', str(args.poll_interval), '--max-wait', str(args.max_wait)]


def run_task(args, client, context, task_id, directory, name, initial=None, preferred=None):
    base = {**context, 'task_id': task_id}
    name = name or task_id
    resume = recover(args, context['billing'], context.get('workspace_id'), context.get('region'),
                     task_id, directory, name, preferred)
    if initial is not None:
        emit({**base, **summary(initial), 'phase': 'submitted', 'resume_args': resume}, client.key)
        if args.no_wait:
            return 0
    elif not args.wait:
        doc = client.query(task_id)
        emit({**base, **summary(doc), 'phase': 'status'}, client.key)
        return 0
    saved = []
    doc = None
    try:
        doc = poll(client, task_id, args.poll_interval, args.max_wait, initial)
        state = doc['output']['task_status']
        if state != 'SUCCEEDED':
            emit({**base, **summary(doc), 'phase': 'finished'}, client.key)
            return 1
        download_results(client, doc, directory, name, saved, preferred)
    except (RunnerError, KeyboardInterrupt) as exc:
        extra = summary(doc) if doc is not None else summary(initial) if initial is not None else {}
        emit({**base, **extra, 'phase': 'download_failed' if doc is not None else 'wait_incomplete',
              'error': str(exc) if isinstance(exc, RunnerError) else '用户中断；未取消任务。',
              'resumable': True, 'resume_args': resume, 'files': saved}, client.key)
        return 130 if isinstance(exc, KeyboardInterrupt) else 1
    emit({**base, **summary(doc), 'phase': 'downloaded', 'files': saved}, client.key)
    return 0


def main(argv=None):
    args = parser().parse_args(argv)
    key = None
    try:
        if args.command in ('validate', 'submit'):
            billing, workspace, region, payload = load_request(args.request)
            if args.command == 'validate':
                counts = Counter(item['type'] for item in payload['input'].get('media', []))
                emit({'valid': True, 'billing': billing, 'model': payload['model'], 'media_counts': dict(counts)})
                return 0
        else:
            billing = args.billing
            workspace = region = None
            if billing == 'token-plan':
                require(args.workspace_id is None and args.region is None,
                        'token-plan 模式不接受 --workspace-id/--region。')
                require(args.command != 'list', 'Token Plan 未提供任务列表接口；请用 status 查询已知 task_id。')
            else:
                require(isinstance(args.workspace_id, str) and isinstance(args.region, str),
                        '按量付费模式需要 --workspace-id 和 --region。')
                workspace, region = args.workspace_id, args.region
                check_context(workspace, region)
            if getattr(args, 'task_id', None) is not None:
                check_task_id(args.task_id)
        if args.command in ('submit', 'status'):
            directory, name, name_format = output_settings(args)
        if args.command == 'list':
            filters = list_filters(args)
        if args.command == 'cancel':
            require(args.confirm, '取消任务需显式传入 --confirm。')
        key, source = read_key(billing, workspace, region, interactive=args.command != 'auth-check')
        if args.command == 'auth-check':
            emit({'available': True, 'billing': billing, 'source': source, 'verified_remotely': False}, key)
            return 0
        client = Client(billing, workspace, region, key)
        context = {'billing': billing}
        if billing != 'token-plan':
            context.update(workspace_id=workspace, region=region)
        if args.command == 'submit':
            initial = client.create(payload)
            context['model'] = payload['model']
            return run_task(args, client, context, initial['output']['task_id'], directory, name,
                            initial, payload['parameters'].get('output_format'))
        if args.command == 'status':
            return run_task(args, client, context, args.task_id, directory, name, preferred=name_format)
        if args.command == 'list':
            emit({**context, **list_summary(client.api('GET', TASKS + filters))}, key)
            return 0
        status = client.query(args.task_id)['output']['task_status']
        if status != 'PENDING':
            emit({**context, 'task_id': args.task_id, 'task_status': status, 'cancel_sent': False}, key)
            return 1
        client.api('POST', f'{TASKS}/{args.task_id}/cancel')
        emit({**context, 'task_id': args.task_id, 'cancel_accepted': True}, key)
        return 0
    except RunnerError as exc:
        emit({'error': str(exc)}, key, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        emit({'error': '用户中断。'}, key, file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())
