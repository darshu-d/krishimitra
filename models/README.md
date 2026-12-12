# Leaf disease model

Put your trained MMNet model here as `mmnet.tflite`. It is not committed to git
(see `.gitignore`), so copy it in after cloning.

`labels.json` lists the class names in the order of the model's output. The
file in the repo is the 38-class PlantVillage order; replace it if your model
was trained on different classes.

Any TFLite image classifier with one image input (`[1, H, W, 3]`, float32 or
int8/uint8 quantised) and one probability or logit output works. The input
size is read from the model.

To check the model is picked up:

```bash
curl -s localhost:8000/api/health | jq .leaf_model   # true
curl -s -F image=@leaf.jpg localhost:8000/api/chat/photo | jq .tool_outputs.diagnose_leaf
```
