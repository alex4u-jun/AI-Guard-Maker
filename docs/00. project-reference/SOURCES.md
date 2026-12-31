# Sources and Attributions

**AI Guard | Wonjun Lee | Project Portfolio | 2024–2026**

This document lists the external materials, datasets, models, libraries, and development tools used to develop the initial prototype and the current commercial core engine, `ai-guard-pro`, with the source and scope of use for each. The scope of my own work and of the partner company's work is described separately in [CONTRIBUTIONS.md](CONTRIBUTIONS.md).

## 1. Prior Work and Technical References

For the initial design, I surveyed the AI guardrail technology, AI security threat cases, and risk taxonomies available in 2024.

| Source | Role |
| --- | --- |
| [OWASP Top 10 for LLM Applications v1.1 (April 2024)](https://genai.owasp.org/resource/llm-top-10-for-llms-v1-1/) | Reference for analyzing LLM security threats and for designing my own risk categories and detection criteria |
| [Llama Guard — Inan et al. (2023)](https://arxiv.org/abs/2312.06674) | Reference for safety classification of AI inputs and outputs, the risk category taxonomy, and model design |
| [NVIDIA NeMo Guardrails](https://github.com/NVIDIA/NeMo-Guardrails) | Comparison of guardrail structures based on policies and dialogue flows |
| [Microsoft Azure AI Content Safety](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/overview), Azure Content Filter | Comparison of inspection methods for harmful content and prompt attacks |
| [Guardrails AI](https://github.com/guardrails-ai/guardrails) | Comparison of validator-based input and output inspection and response methods |

The sources above are prior-art references. I used them to compare the functions and limitations of existing guardrails and to make AI Guard's own design direction concrete. The actual models and development tools are listed separately below.

## 2. Early Prototype — Data Sources

| Source | Role |
| --- | --- |
| [Lakera AI, gandalf_ignore_instructions](https://huggingface.co/datasets/Lakera/gandalf_ignore_instructions) | Public dataset used to research and collect initial prompt injection data (MIT License) |
| [Hugging Face Datasets](https://huggingface.co/datasets) | Research channel for public AI security and safety datasets |
| [GitHub](https://github.com/) and online AI security cases | Research channel for attack queries and their variants |
| [ChatGPT](https://chatgpt.com/) | Generation of some synthetic queries |

I combined external materials, AI-generated queries, and queries I wrote myself to build 4,552 initial cases for risk analysis, then classified and labeled them according to the detection criteria of six risk domains. In the table, a public dataset indicates the original source, and a general platform or online cases indicate a research channel.

For Gemma fine-tuning, I built a follow-up dataset that is separate from the initial Excel dataset. The follow-up training file `train_guardrail_v2.jsonl` consists of 4,800 records in total, including repeated queries (148 distinct query texts). The materials below describe the composition of the submission samples and their relationship to the early internal manual evaluation data.

- [Dataset Description](../01.%20early-development/04.%20datasets/dataset-description.md): dataset composition and how the data was used
- [Training Sample](../01.%20early-development/04.%20datasets/training-sample.csv): sample of the Gemma fine-tuning training data
- [Manual Review Sample](../01.%20early-development/04.%20datasets/test-sample.csv): sample of evaluation queries selected for review from the initial query dataset

## 3. Early Prototype — Prompt Engineering and Fine-tuning

| Source | Role |
| --- | --- |
| [OpenAI GPT-4o mini](https://openai.com/index/gpt-4o-mini-advancing-cost-efficient-intelligence/) | Used for the initial Prompt Checker and query reconstruction, and to generate training rationales and some queries |
| [Meta Llama Guard — Model Family](https://huggingface.co/meta-llama) | Initial fine-tuning-based risk classification experiments |
| [Google Gemma 3 4B IT](https://huggingface.co/google/gemma-3-4b-it) | Pretrained model used for LoRA fine-tuning after its [release on March 12, 2025](https://developers.googleblog.com/introducing-gemma3/) |
| [Hugging Face Spaces](https://huggingface.co/spaces) | Environment for initial data preprocessing and model training |
| [LoRA — Hu et al. (2021)](https://arxiv.org/abs/2106.09685) | Parameter-efficient fine-tuning method |
| [Weights & Biases](https://wandb.ai/) | Checking initial training progress and results |

The identifier of the resulting model used in the initial Llama Guard family experiments is `CYBERKR/Llamaguard_1230_edit`. The LoRA training process and code for Gemma 3 4B are in [FINE-TUNING.md](../01.%20early-development/02.%20fine-tuning/FINE-TUNING.md) and [training_test.py](../01.%20early-development/02.%20fine-tuning/training_test.py).

| Framework / Tool | Role |
| --- | --- |
| [Hugging Face Transformers](https://github.com/huggingface/transformers), [Datasets](https://github.com/huggingface/datasets) | Loading the model and tokenizer, processing training data |
| [PEFT](https://github.com/huggingface/peft), [TRL](https://github.com/huggingface/trl) | LoRA adapter and supervised fine-tuning |
| [bitsandbytes](https://github.com/bitsandbytes-foundation/bitsandbytes) | 8-bit model loading |
| [llama.cpp](https://github.com/ggml-org/llama.cpp), [Ollama](https://ollama.com/) | GGUF conversion of the trained model and setup of a local inference environment |
| [Vast.ai](https://vast.ai/) | Rented cloud GPU environment for model training and experiments |
| [Python](https://www.python.org/), [Node.js](https://nodejs.org/) | Runtime environments for the initial inspection logic and web application |
| [React](https://react.dev/), [Express](https://expressjs.com/) | Implementation of the initial user and admin interfaces and backend API; versions declared in the initial package.json: `^18.2.0` / `^4.21.2` |
| [Axios](https://github.com/axios/axios), [Chart.js](https://www.chartjs.org/), [react-chartjs-2](https://github.com/reactchartjs/react-chartjs-2) | Initial API calls and admin dashboard visualization |
| [markdown-to-jsx](https://github.com/quantizor/markdown-to-jsx) | Markdown display of AI responses in the initial user interface |

The Prompt Checker in the initial prototype used GPT-4o mini. The initial risk classification model that I developed with LoRA fine-tuning is not used in the current core engine.

## 4. Current Core Engine — Models and Infrastructure

| Source | Role |
| --- | --- |
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | Generates 1,024-dimensional embeddings of queries and attack patterns |
| [Google Gemma 4 26B A4B IT](https://huggingface.co/google/gemma-4-26B-A4B-it) | Upstream model of the current local LLM |
| [cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit](https://huggingface.co/cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit) | Checkpoint quantized to AWQ 4-bit and published by an external developer; used for Query Rewrite and risk classification |
| [vLLM](https://github.com/vllm-project/vllm) | Local model serving through an OpenAI-compatible API |
| [PostgreSQL](https://www.postgresql.org/), [pgvector](https://github.com/pgvector/pgvector) | Storage of policy and inspection data, vector similarity search |

The core engine's [Model Configuration](../../ai-guard-pro/ai-guard-pro/app/core/config.py) uses `BAAI/bge-m3` and the `gemma-26b` serving alias. The internal model server uses the Gemma AWQ checkpoint above as its deployment configuration. The AWQ 4-bit quantization was done by an external developer. I integrated that checkpoint into the engine's model server.

### Evaluation Data

The data used for the performance evaluation of the core engine is kept separate from the training data and internal manual evaluation data of the initial prototype. The source and composition of the evaluation data, the evaluation method, the scope of disclosure, and the reproduction materials are maintained in [EVALUATION.md](../03.%20current-system/EVALUATION.md).

## 5. Current Core Engine — Software Dependencies

The following are the main libraries and runtime environments used to implement the core engine. Versions are the values declared in the [requirements.txt](../../ai-guard-pro/ai-guard-pro/requirements.txt) and [Dockerfile](../../ai-guard-pro/ai-guard-pro/Dockerfile) of the submitted source code.

### Runtime, API, Database and Models

| Dependency | Declared Version | Role |
| --- | --- | --- |
| [Python](https://www.python.org/) | 3.12 | Core runtime (Docker base) |
| [FastAPI](https://pypi.org/project/fastapi/), [Uvicorn](https://pypi.org/project/uvicorn/) | 0.115.0 / 0.32.1 | API framework, ASGI server |
| [Pydantic](https://pypi.org/project/pydantic/), [pydantic-settings](https://pypi.org/project/pydantic-settings/) | 2.10.3 / 2.6.1 | API schema, configuration |
| [SQLAlchemy](https://pypi.org/project/SQLAlchemy/), [psycopg2-binary](https://pypi.org/project/psycopg2-binary/) | 2.0.36 / 2.9.10 | Database access |
| [pgvector Python](https://pypi.org/project/pgvector/) | 0.4.2 | Vector database integration |
| [sentence-transformers](https://pypi.org/project/sentence-transformers/), [Transformers](https://pypi.org/project/transformers/) | 5.3.0 / 5.3.0 | Embedding, model infrastructure |
| [PyTorch](https://pypi.org/project/torch/) | 2.11.0 | Tensor and model runtime |
| [OpenAI Python SDK](https://pypi.org/project/openai/) | 2.8.1 | Model API and local vLLM integration |
| [Anthropic SDK](https://pypi.org/project/anthropic/), [Google Generative AI SDK](https://pypi.org/project/google-generativeai/) | 0.34.2 / 0.8.3 | Selectable external model providers |
| [HTTPX](https://pypi.org/project/httpx/), [python-jose](https://pypi.org/project/python-jose/), [python-multipart](https://pypi.org/project/python-multipart/) | 0.28.1 / 3.3.0 / 0.0.20 | HTTP client, JWT, file upload |

The [Model Providers](../../ai-guard-pro/ai-guard-pro/app/providers/) are set up to connect to Ollama, OpenAI, Claude, Gemini, and vLLM. The current deployment, which centers on internal networks, uses the local model serving configuration in Section 4.

### Document Extraction and OCR

| Dependency | Declared Version | Role |
| --- | --- | --- |
| [PyMuPDF](https://pypi.org/project/PyMuPDF/), [EasyOCR](https://pypi.org/project/easyocr/) | 1.25.5 / 1.7.1 | PDF text extraction, OCR |
| [Pillow](https://pypi.org/project/Pillow/), [NumPy](https://pypi.org/project/numpy/) | 11.2.1 / 2.4.3 | Image and array processing |
| [python-docx](https://pypi.org/project/python-docx/), [docx2txt](https://pypi.org/project/docx2txt/) | 1.1.2 / 0.9 | Word text extraction |
| [openpyxl](https://pypi.org/project/openpyxl/), [xlrd](https://pypi.org/project/xlrd/) | 3.1.5 / 2.0.2 | Excel text extraction |
| [python-pptx](https://pypi.org/project/python-pptx/), [lxml](https://pypi.org/project/lxml/) | 1.0.2 / 6.0.4 | PowerPoint and XML/HWPX document processing |

The document processing and OCR libraries are used in AI Guard's file inspection and data loss prevention (DLP) pipeline.

## 6. Development Tools and AI Assistance

| Tool | Role |
| --- | --- |
| [Visual Studio Code](https://code.visualstudio.com/) | Writing and debugging the source code of the initial prototype and the core engine, and development in the cloud-based training environment |
| [Claude (Anthropic)](https://claude.ai/) | Support for error analysis, debugging, refactoring, and performance optimization of existing code |
| [ChatGPT (OpenAI)](https://chatgpt.com/) | Generation of initial synthetic queries (see Section 2) and support for organizing the structure and wording of the portfolio documents, and draft generation from my source code of the flowcharts (SVG) and graph images in these documents |

I reviewed and revised the code changes, wording, and diagrams that AI tools suggested or generated. The scope of my individual contribution during development is described in [CONTRIBUTIONS.md](CONTRIBUTIONS.md#5-ai-assisted-development-and-attribution).

## 7. Attribution and Distribution Scope

This repository consists of a source code snapshot for admissions review and selected early development materials. The rights to external datasets, models, and software belong to their original sources and are subject to each license and its redistribution terms. Public materials are selected with personal information, enterprise confidential information, operational credentials, and redistribution terms taken into account.
