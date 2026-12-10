import base64

def gen_image_with_retry(cfg, prompt, out_path, size="1024x576", max_retries=5):
    bcfg = cfg.get("omniroute", {})
    base = bcfg.get("base_url", "http://127.0.0.1:20128")
    model = bcfg.get("image_model", "antigravity/gemini-3.1-flash-image")
    token = get_token(cfg)

    body = {"model": model, "prompt": prompt, "n": 1, "size": size}
    url = f"{base}/v1/images/generations"

    for attempt in range(1, max_retries + 1):
        try:
            r = subprocess.run(
                [
                    "curl", "-s", "-X", "POST", url,
                    "-H", "Content-Type: application/json",
                    "-H", f"Authorization: Bearer {token}",
                    "-d", json.dumps(body),
                ],
                capture_output=True, text=True, timeout=180,
            )
            res_json = json.loads(r.stdout)

            data_item = res_json["data"][0]
            if "b64_json" in data_item and data_item["b64_json"]:
                b64_data = data_item["b64_json"]
                out_path.write_bytes(base64.b64decode(b64_data))
            elif "url" in data_item and data_item["url"]:
                img_url = data_item["url"]
                subprocess.run(
                    ["curl", "-s", "-L", img_url, "-o", str(out_path)],
                    capture_output=True, text=True, timeout=120,
                )

            if out_path.exists() and out_path.stat().st_size > 0:
                return True
        except Exception as exc:
            print(f"scenes: attempt {attempt} failed ({exc}); retrying in {attempt * 5}s...", file=sys.stderr)

        time.sleep(attempt * 5)

    raise RuntimeError(f"FATAL: Image generation failed after {max_retries} retries for prompt: {prompt}")
