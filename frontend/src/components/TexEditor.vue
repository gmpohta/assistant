<template>
  <textarea ref="editorRef"></textarea>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import CodeMirror from 'codemirror'
import 'codemirror/lib/codemirror.css'
import 'codemirror/mode/javascript/javascript'
import 'codemirror/addon/edit/closebrackets'


const emit = defineEmits(["ready"]);
const editorRef = ref(null)
let editor = null

onMounted(() => {
  editor = CodeMirror.fromTextArea(editorRef.value, {
    mode: 'javascript',
    lineNumbers: true,
    autoCloseBrackets: true,
    tabSize: 2,
  });

  emit("ready", editor);
})

onBeforeUnmount(() => {
  if (editor) {
    editor.toTextArea()
    editor = null
  }
})
</script>