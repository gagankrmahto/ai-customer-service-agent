# Using Gemma Local LLM with Customer Agent

This guide explains how to use the Gemma language model locally with the Customer Service Agent, powered by Ollama.

## Prerequisites

### 1. Install Ollama

Ollama allows you to run Gemma and other LLMs locally without API costs.

**Download and Install:**
- Visit [ollama.ai](https://ollama.ai)
- Download the version for your OS (Windows, macOS, or Linux)
- Follow the installation instructions

### 2. Pull the Gemma Model

After installing Ollama, open a terminal and pull the Gemma3 model:

```bash
ollama pull gemma3:27b
```

Or choose a Gemma/Gemma3 variant:
- `gemma3:27b` - 27B parameter version (recommended for best quality) ⭐
- `gemma3:9b` - 9B parameter version (good balance of speed/quality)
- `gemma3:2b` - 2B parameter version (fastest, lower quality)
- `gemma:latest` - Original Gemma (legacy, use Gemma3 instead)
- `gemma:7b` - Original Gemma 7B version

Example:
```bash
ollama pull gemma3:27b
```

## Configuration

### 1. Update Environment Variables

Edit your `.env` file (or create one from `env_template.txt`):

```bash
# Switch to Gemma provider
MODEL_PROVIDER=gemma

# Specify the Gemma3 model (must match what you pulled)
GEMMA_MODEL=gemma3:27b

# Ollama server address (default is localhost:11434)
OLLAMA_BASE_URL=http://localhost:11434
```

### 2. Update Config File (Optional)

Edit `config/config.yaml` if needed:

```yaml
agent:
  name: "CustomerServiceAgent"
  provider: "gemma"  # Set to "gemma" instead of "gemini"

gemma:
  model: "gemma3:27b"  # Match the model you pulled
  base_url: "http://localhost:11434"
```

## Running the Agent with Gemma

### Step 1: Start Ollama Server

In a terminal, start the Ollama server:

```bash
# On Windows (if installed to default location)
ollama serve

# Or if added to PATH
ollama serve
```

You should see output like:
```
pulling manifest
pulling 302244c6d500
pulling 4fc...
pulling 8fa...
pulling 6c...
Verifying sha256 digest
writing manifest
success

listening on 127.0.0.1:11434
```

### Step 2: Start the Customer Agent

In another terminal, start the agent:

```bash
# Quick start with Gemma3:27b
python quickstart.py

# Or manual run
python run_agent.py
```

### Step 3: Verify It's Working

The agent should print something like:
```
Using Gemma model: gemma3:27b via Ollama at http://localhost:11434
Server running on http://0.0.0.0:8000
```

## Testing the Agent

Run the test suite:

```bash
python test_agent.py
```

Or test with a manual request:

```bash
# In another terminal, send a test request
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"user_message": "What are your business hours?"}'
```

## Performance Considerations

### Model Selection

| Model | Speed | Quality | Memory | Notes |
|-------|-------|---------|--------|-------|
| gemma3:2b | ⚡ Fastest | Lower | ~4GB | Entry-level, very fast |
| gemma3:9b | ⚡⚡ Fast | Good | ~12GB | Good balance |
| gemma3:27b | ⚡⚡⚡ Medium | **Best** | ~50GB | **Recommended** ⭐ |
| gemma:2b | ⚡ Fastest | Lower | ~3GB | Original Gemma (legacy) |
| gemma:7b | ⚡⚡⚡ Medium | Good | ~8GB | Original Gemma |
| gemma:13b | ⚡⚡⚡⚡ Slower | Better | ~25GB | Original Gemma |

**Recommended:** Use `gemma3:27b` for the best quality and reasoning capabilities.

### Optimization Tips

1. **Use GPU Acceleration** (if available):
   - NVIDIA: Install CUDA and cuDNN
   - AMD: Install ROCm
   - Ollama will auto-detect and use GPU if available

2. **For faster responses** (trade quality for speed):
   ```bash
   ollama pull gemma3:9b  # Instead of 27b
   # Then update GEMMA_MODEL=gemma3:9b in .env
   ```

3. **For better quality** (trade speed for quality):
   ```bash
   ollama pull gemma3:27b  # Primary recommendation
   # Update GEMMA_MODEL=gemma3:27b in .env
   ```

4. **Monitor Memory** while running:
   ```bash
   # On Windows (Task Manager or)
   wmic OS get TotalVisibleMemorySize,FreePhysicalMemory
   ```

## Troubleshooting

### Connection Error: "Cannot connect to Ollama"

**Problem:** `Cannot connect to Ollama server at http://localhost:11434`

**Solutions:**
1. Make sure Ollama is running: `ollama serve`
2. Check if the port is correct in `.env` (default: 11434)
3. If using remote Ollama, update `OLLAMA_BASE_URL` to the remote address

### Model Not Found

**Problem:** `Error: model not found`

**Solution:** Pull the model first:
```bash
ollama pull gemma:latest
```

### Out of Memory

**Problem:** Agent crashes or hangs with OOM errors

**Solutions:**
1. Use a smaller model: `ollama pull gemma3:9b` (instead of gemma3:27b)
2. Close other applications
3. Increase system memory or swap
4. Use quantized models (more memory efficient)

### Slow Responses

**Solutions:**
1. Check if Ollama is using GPU (run `ollama serve` in verbose mode)
2. Use a faster model: `ollama pull gemma3:9b` (instead of gemma3:27b)
3. Reduce concurrent requests
4. Increase Ollama context window if needed

## Switching Back to Gemini

To switch back to Google Gemini:

1. Update `.env`:
```bash
MODEL_PROVIDER=gemini
GEMINI_API_KEY=your_api_key_here
```

2. Restart the agent:
```bash
python run_agent.py
```

No code changes needed - it's a simple configuration switch!

## Advanced Configuration

### Custom Ollama Server

To use a remote Ollama instance:

```bash
# .env file
MODEL_PROVIDER=gemma
OLLAMA_BASE_URL=http://192.168.1.100:11434  # Your server IP
GEMMA_MODEL=gemma3:27b
```

### Using Other Models with Ollama

You can use other models besides Gemma:

```bash
# Pull another model
ollama pull llama2
ollama pull mistral
ollama pull neural-chat

# Update .env
GEMMA_MODEL=llama2:latest  # (reuse variable, works for any model)
```

## References

- [Ollama Documentation](https://github.com/ollama/ollama)
- [Google Gemma Model](https://ai.google.dev/gemma)
- [Ollama Model Library](https://ollama.ai/library)

## Support

If you encounter issues:

1. Check the logs in the terminal where the agent is running
2. Verify Ollama is running: `ollama serve`
3. Test Ollama directly: `curl http://localhost:11434/api/tags`
4. Check that the model is installed: `ollama list`
