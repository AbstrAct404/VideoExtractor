import os
import json
from openai import OpenAI

# ── 配置 ──
API_KEY = os.environ.get("DASHSCOPE_API_KEY")
if not API_KEY:
    print("❌ 请先设置环境变量 DASHSCOPE_API_KEY")
    print("   export DASHSCOPE_API_KEY='sk-xxxxxx'")
    exit(1)

BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

# ── 视频剧情描述(示例) ──
VIDEO_PLOT = """
一部3分钟的AI短视频脚本: 
场景1: 远距镜头, 从月球上的基地遥遥俯瞰地球。
场景2: 视角向下, 以主角第一人称视角,从地球到来自位于自己身前《赛博朋克:边缘行者》的露西发端再渐渐挪到地下, 主角伸手掌心向上惊讶地看看自己的手掌。
场景3: 前方的露西仰头看天, 背着双手,右手在左手上面, 每秒两次地右手四根手指轻轻勾动, 就像是在邀请主角靠近一些。
场景4: 前方的露西偏头回头看了一眼, 然后很快地半转过身身体朝右方面朝主角, 保持背手, 弯腰40度对着主角微微一笑。
"""

# ── Prompt: 要求结构化场景分析 ──
ANALYSIS_PROMPT = f"""你是一位专业的视频内容分析师。请对以下视频剧情描述进行结构化场景分析。

输出格式要求(JSON): 
{{
  "title": "视频标题建议",
  "genre": "视频类型",
  "target_audience": "目标受众",
  "total_duration_estimate": "预估总时长",
  "scenes": [
    {{
      "scene_id": 1,
      "description": "场景描述",
      "visual_elements": ["视觉元素列表"],
      "mood": "情绪/氛围",
      "suggested_duration": "建议时长",
      "camera_movement": "镜头运动建议",
      "audio_suggestion": "音频/配乐建议"
    }}
  ],
  "overall_style": "整体风格建议",
  "key_message": "核心信息",
  "improvement_suggestions": ["改进建议列表"]
}}

视频剧情描述: 
{VIDEO_PLOT}

请严格按 JSON 格式输出, 不要添加其他内容。"""


def call_model(model_name: str, prompt: str) -> str:
    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": "你是一位专业的视频内容分析师, 擅长结构化分析。请严格按 JSON 格式输出。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
        max_tokens=2000,
    )
    return response.choices[0].message.content


def main():
    models = ["qwen-plus", "qwen-max"]

    for model in models:
        print(f"\n{'='*60}")
        print(f"  模型: {model}")
        print(f"{'='*60}\n")

        try:
            result = call_model(model, ANALYSIS_PROMPT)
            print(result)

            # 尝试解析 JSON 验证输出结构
            try:
                parsed = json.loads(result)
                print(f"\nJSON 解析成功, 共 {len(parsed.get('scenes', []))} 个场景")
            except json.JSONDecodeError:
                # 可能返回 markdown 代码块包裹的 JSON
                cleaned = result.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0]
                    parsed = json.loads(cleaned)
                    print(f"\nJSON 解析成功(去除代码块), 共 {len(parsed.get('scenes', []))} 个场景")
                else:
                    print("\nJSON 解析失败, 模型输出非标准 JSON")

            # 保存结果
            output_file = f"video_script_output_{model}.json"
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(result)
            print(f"结果已保存到 {output_file}")

        except Exception as e:
            print(f"调用 {model} 失败: {e}")


if __name__ == "__main__":
    main()
