 # To test this script outside IUT, you should be have an instance of ollama on your computer and can test in comment off the client declaration
import asyncio
from pathlib import Path

from v_crop_rag import config
from v_crop_rag.ollama_client.ollama_wrapper_iut import OllamaWrapper
from v_crop_rag.ollama_client.vlm import OllamaVLM
from v_crop_rag.service.prompts import build_extraction_prompt


# MODEL = "qwen3-vl:8b-instruct"
# Home model
#MODEL = "qwen3-vl:2b-instruct" 

IMAGE_PATH = Path("dataset/desktop_0.jpg")


async def main():

    # client initialization
    client = OllamaWrapper(base_url=config.OLLAMA_URL, timeout_s=config.INDEXING_TIMEOUT_S)
    
    # client = OllamaWrapper(base_url="http://localhost:11434")

    if not await client.is_server_running():
        raise SystemExit(f"The Ollama server is not reachable at {config.OLLAMA_URL}.")
    
    #  vlm call
    vlm = OllamaVLM(
        client=client,
        model=config.VLM_MODEL,
        temperature=config.VLM_TEMPERATURE,
        think=config.VLM_THINK,
        num_predict=config.VLM_NUM_PREDICT,
    )

    prompt = build_extraction_prompt()


    # test 
    raw_response= await vlm.generate(prompt=prompt, image=IMAGE_PATH)

    print(f"Raw Response from VLM : {raw_response}")
    print(f"LENGTH characters from response VLM : {len(raw_response)}")
    print(f"VLM temperature : {vlm.temperature}")

if __name__  == "__main__":
    asyncio.run(main())