import re
from datetime import datetime
from functools import wraps

import execjs
import requests
from bs4 import BeautifulSoup
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # 允许所有来源访问所有路由


# 参数验证装饰器
def validate_post_params(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 获取JSON数据
        data = request.get_json()
        if not data:
            return jsonify({'error': '请求必须包含JSON数据'}), 400

        # 验证必要参数
        url = data.get('url')
        cookie = data.get('cookie')

        if url is None or cookie is None:
            return jsonify({'error': '缺少笔记链接或cookie参数'}), 400

        return f(url, cookie, *args, **kwargs)

    return decorated_function


@app.route('/api/xhs/note', methods=['POST'])
@validate_post_params
def get_xhs_note_data(url, cookie):
    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'zh-CN,zh;q=0.9',
        'cache-control': 'max-age=0',
        'cookie': cookie,
        'priority': 'u=0, i',
        'sec-ch-ua': '"Chromium";v="91", "Not A;Brand";v="99"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'document',
        'sec-fetch-mode': 'navigate',
        'sec-fetch-site': 'same-origin',
        'sec-fetch-user': '?1',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    response = requests.get(url, headers=headers)
    response.encoding = 'utf-8'  # 强制使用UTF-8编码
    html_content = response.text
    soup = BeautifulSoup(html_content, 'html.parser')

    target_scripts = []
    for i, script in enumerate(soup.find_all('script')):
        if script.string and 'window.__INITIAL_STATE__' in script.string:
            target_scripts.append(script.string)
    if not target_scripts:
        return {"status": "fail"}
    ctx = execjs.compile("""
            var window = {};
            var console = {
                log: function(msg) { /* Python端会捕获 */ }
            };
            function tryScript(script) {
                try {
                    eval(script);
                    return {
                        success: true,
                        state: window.__INITIAL_STATE__,
                        error: null
                    };
                } catch(e) {
                    return {
                        success: false,
                        state: null,
                        error: e.message
                    };
                }
            }
            """)
    results = []
    for i, script in enumerate(target_scripts):
        result = ctx.call("tryScript", script)
        results.append(result)
        if result['error']:
            print(f"错误信息: {result['error']}")
        if result['state']:
            note_id = url.split('?')[0].split('/')[-1]
            try:
                note = result['state']['note']['noteDetailMap'][note_id]['note']
            except Exception:
                return {"status": "fail"}
            title = note['title']  # 标题
            desc = note['desc']
            pattern = r'#[^\s\[]+\[话题\]#'
            content = re.sub(pattern, '', desc).strip()  # 正文
            tagList = note['tagList']  # 标签
            imageList = note['imageList']  # 图片
            user = note['user']
            nickname = user['nickname']  # 博主昵称
            userId = user['userId']  # 博主ID
            xsecToken = user['xsecToken']  # 标题
            userLink = f'https://www.xiaohongshu.com/user/profile/{userId}?xsec_token={xsecToken}&xsec_source=pc_feed'  # 博主主页链接
            timestamp = note['time']
            dt = datetime.fromtimestamp(timestamp / 1000)
            time = dt.strftime('%Y-%m-%d %H:%M:%S')
            interactInfo = note['interactInfo']
            likedCount = convert_number_expression(interactInfo['likedCount'])  # 点赞
            collectedCount = convert_number_expression(interactInfo['collectedCount'])  # 收藏
            commentCount = convert_number_expression(interactInfo['commentCount'])  # 评论
            shareCount = convert_number_expression(interactInfo['shareCount'])  # 分享
            images = []
            for image in imageList:
                images.append(image['urlDefault'])
            image_str = ",".join(images)  # 图片列表文本
            tags = []
            for tag in tagList:
                if tag['type'] == 'topic':
                    tags.append(f"#{tag['name']}")
            tag_str = ",".join(tags)  # 标签列表文本
            return {"status": "success",
                    'data': {'noteId': note_id, 'title': title, 'content': content, 'time': time,
                             'tag_str': tag_str, 'likedCount': likedCount, 'collectedCount': collectedCount,
                             'commentCount': commentCount, 'shareCount': shareCount, 'nickname': nickname,
                             'userLink': userLink, 'image_str': image_str}}
    return {"status": "fail", 'data': {}}


def convert_number_expression(s):
    wan_match = re.match(r'(\d+\.?\d*)万', s)
    if wan_match:
        num = float(wan_match.group(1)) * 10000
        if num.is_integer():
            return str(int(num))
        return s  # 如果不是整数，返回原字符串

    # 尝试匹配"X+"模式
    plus_match = re.match(r'(\d+)\+', s)
    if plus_match:
        return plus_match.group(1)
    # 尝试匹配纯数字
    if s.isdigit():
        return s
    return s


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
