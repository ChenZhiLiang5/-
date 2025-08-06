<script setup>
import Form from './components/Form.vue'
</script>

<template>
  <main>
    <h2>小红书数据助手</h2>
    <Form />
  </main>
</template>

<style scoped>
  main {
    padding: 1rem;
  }
  h2 {
    font-size: calc(1.5rem + 0.3vw);
    margin-bottom: 1rem;
  }
  code {
    font-size: 0.875em;
    color: #d63384;
    word-wrap: break-word;
  }
</style>
