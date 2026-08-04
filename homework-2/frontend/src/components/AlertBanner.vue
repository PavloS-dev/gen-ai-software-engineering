<script setup>
import { watch, ref, onBeforeUnmount } from 'vue'
import { state, clearNotification } from '../store/tickets'

const visible = ref(false)
let timer = null

watch(
  () => state.notification,
  (notification) => {
    clearTimeout(timer)
    if (notification) {
      visible.value = true
      timer = setTimeout(() => {
        visible.value = false
      }, 5000)
    }
  }
)

onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <div
    v-if="state.notification && visible"
    class="alert-banner"
    :class="state.notification.type"
    role="alert"
  >
    <span>{{ state.notification.message }}</span>
    <button class="alert-close" type="button" @click="visible = false; clearNotification()">&times;</button>
  </div>
</template>

<style scoped>
.alert-banner {
  position: fixed;
  top: 1rem;
  right: 1rem;
  left: 1rem;
  max-width: 32rem;
  margin-left: auto;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.75rem 1rem;
  border-radius: 0.5rem;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  font-size: 0.95rem;
}

.alert-banner.success {
  background: #e6f7ed;
  color: #146c3c;
  border: 1px solid #b6e6c9;
}

.alert-banner.error {
  background: #fdecea;
  color: #a3271f;
  border: 1px solid #f5c2be;
}

.alert-close {
  background: none;
  border: none;
  font-size: 1.25rem;
  line-height: 1;
  cursor: pointer;
  color: inherit;
}

@media (max-width: 640px) {
  .alert-banner {
    left: 0.5rem;
    right: 0.5rem;
    top: 0.5rem;
  }
}
</style>
