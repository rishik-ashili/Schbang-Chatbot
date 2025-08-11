
# AI Persona Chatbot: A Digital Clone of Harshil Agrawal

This project is a sophisticated, modern React-based web application that allows users to chat with a fine-tuned AI persona of Harshil Agrawal. The chatbot is powered by a `Meta-Llama-3.1-8B` model, fine-tuned on a custom dataset of Harshil's insights, opinions, and speech patterns. It features real-time fact-checking with the Google Gemini API to mitigate model hallucinations and a clean, aesthetically pleasing user interface.

### **[▶️ https://chatbot-frontend-rho-ten.vercel.app/]**
<img width="1258" height="892" alt="image" src="https://github.com/user-attachments/assets/45a44f1e-9ec0-48f4-8911-80e13765ff14" />

---

## Core Features

*   **Conversational AI Persona:** The core of the application is a fine-tuned Large Language Model that emulates Harshil's distinct tone, knowledge, and conversational style.
*   **Real-Time Fact Verification with Gemini:** To ensure reliability, bot responses are automatically sent to the Google Gemini API. Using its grounding with Google Search capabilities, Gemini verifies factual claims made by the fine-tuned model. If a hallucination is detected, a corrected version is displayed neatly below the original response. This feature can be toggled off to conserve API credits.
*   **Controlled Context Window:** The chatbot intelligently uses the last 2 user prompts and 2 bot responses (a 2-pair chat history) as context for new queries. This engineering decision provides conversational continuity while remaining lightweight and cost-effective for the current compute resources.
*   **Welcome Audio with Cloned Voice:** On loading the application, users are greeted with a "Play Welcome" button that plays an audio message in a cloned voice of Harshil, offering a glimpse into the potential for a fully voice-interactive experience.
*   **Modern & Responsive UI:** A sleek, dark-themed interface built with React and custom CSS, designed for a seamless user experience on any device.

## ⚠️ Major Disclaimer: Performance & Environment

This model was trained and tested in a **Kaggle environment using an NVIDIA P100 / T4 GPU**, where it performs exceptionally well.

*   **On Kaggle:** The model is highly accurate, generating coherent and contextually correct answers with an **inference time of less than 2 seconds** for a 128-token response. Please refer to the notebook's output to see its high-quality performance.
*   **On Current Deployment (Modal):** The current web application is hosted on a platform with different compute resources. As a result, the **token generation speed is noticeably slower** than on Kaggle.

This discrepancy is purely due to the deployment environment's hardware limitations, not a flaw in the model itself.

**[Link to the Kaggle Training & Inference Notebook](https://www.kaggle.com/code/rishikashili/harshil-chatbot)**

<img width="1105" height="646" alt="image" src="https://github.com/user-attachments/assets/9f3adc5f-2939-4755-ac02-29de3df001ad" />

<img width="1226" height="642" alt="image" src="https://github.com/user-attachments/assets/cafbdaef-51ba-41e1-907b-8fa240a46aac" />


---

## The Fine-Tuning Process: Building a Digital Brain

The creation of this AI persona was a multi-step process detailed in the [Kaggle Notebook](https://www.kaggle.com/code/rishikashili/harshil-chatbot).

### 1. Data Collection & Preprocessing

The foundation of the model is a custom dataset scraped from various sources to capture Harshil's knowledge. This was a challenging process involving a mix of tools:
*   **YouTube Transcription:** Custom Python scripts using `pytube` were used to download and transcribe hours of video interviews and podcasts.
*   **Web Scraping:** `Selenium` webdrivers were employed to scrape articles, blog posts, and other text-based content.

### 2. Insight Extraction with LLMs

The raw, unstructured data was too noisy for direct training. To solve this, a powerful LLM (Google Gemini 1.5 Pro with its 1 Million token context window) was used to process the entire corpus of scraped text. It was tasked with extracting key insights, unique opinions, and core memories, effectively distilling the raw data into high-value information.

### 3. Dataset Creation

The extracted insights were then manually curated and transformed into a high-quality Question-Answer dataset. This conversational format is ideal for fine-tuning an instruction-based model. The final dataset is hosted on Hugging Face: [RishikAshili/NEW-HArshil-data](https://huggingface.co/datasets/RishikAshili/NEW-HArshil-data).

### 4. Model Training with Unsloth & LoRA

To make fine-tuning an 8-billion parameter model feasible on a single Kaggle GPU, we used several cutting-edge techniques:

*   **Unsloth:** This powerful library patches Hugging Face Transformers to enable significantly faster training (up to 2x) and a massive reduction in memory usage (up to 60%).
*   **Quantization:** The base model, `unsloth/Meta-Llama-3.1-8B-Instruct-bnb-4bit`, is a 4-bit quantized version. This dramatically reduces the model's size and memory requirements, making it runnable on consumer-grade hardware.
*   **LoRA (Low-Rank Adaptation):** Instead of training all 8 billion parameters, we used LoRA. This freezes the pre-trained model and injects small, trainable "adapter" layers into the attention mechanism (`q_proj`, `k_proj`, `v_proj`, etc.). We only trained these adapters (a tiny fraction of the total parameters), which is incredibly efficient.
*   **SFT (Supervised Fine-Tuning):** The training was performed using the `SFTTrainer` from the `trl` library, which is specifically designed for fine-tuning models on instruction-style datasets.

This combination of techniques allowed for the efficient and effective transfer of Harshil's "knowledge" into the Llama 3.1 architecture.

---

## 🎤 Voice Cloning Demonstration & Potential

The "Play Welcome" audio is a sample created using advanced voice cloning technology. This demonstrates the exciting potential to make the chatbot fully interactive.

Given adequate compute resources and API credits for a high-quality Text-to-Speech service, **every response from the bot could be converted into Harshil's cloned voice in real-time**. This feature is currently not fully implemented due to the significant cost associated with making an API call for every generated message.

---

## Challenges and Future Improvements

*   **Model Hallucination:** While mitigated by Gemini fact-checking, the base model can still hallucinate. This is primarily due to the limited size of the training dataset and the use of a heavily quantized model.
*   **Data Scaling & Automation:** The data collection and QA-pair generation was a labor-intensive process. Future work involves:
    *   Scraping a wider variety of data to improve the model's breadth of knowledge.
    *   Automating the generation of question-answer pairs from extracted insights to scale the dataset more efficiently.
*   **Compute Resources:** The single biggest bottleneck. Access to more powerful GPUs would allow for:
    *   Using a larger, more capable base model (e.g., a 70B parameter model).
    *   Training with a less compressed, higher-precision model (e.g., 8-bit or bfloat16) to improve nuance and reduce hallucinations.
    *   Deploying the model on a GPU-powered server for fast, real-time inference on the web application.

## Tech Stack

*   **Frontend:** React, Vite, CSS
*   **Model Hosting:** Modal
*   **AI & ML:**
    *   **Fine-Tuning:** Python, Unsloth, Hugging Face (`transformers`, `peft`, `datasets`, `trl`)
    *   **Fact-Checking:** Google Gemini API (`gemini-1.5-flash`)
    *   **Base Model:** `Meta-Llama-3.1-8B-Instruct`

## Local Setup and Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/your-username/your-repo-name.git
    cd your-repo-name
    ```

2.  **Install dependencies:**
    ```bash
    npm install
    ```

3.  **Set up environment variables:**
    Create a `.env` file in the root of the project and add your Google Gemini API key:
    ```
    VITE_GEMINI_API_KEY="YOUR_GEMINI_API_KEY_HERE"
    ```

4.  **Run the development server:**
    ```bash
    npm run dev
    ```

The application will be available at `http://localhost:5173`.
