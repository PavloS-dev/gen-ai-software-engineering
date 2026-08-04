<script setup>
import AlertBanner from './components/AlertBanner.vue'
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <RouterLink to="/" class="brand">🎧 Support Tickets</RouterLink>
      <nav class="app-nav">
        <RouterLink to="/" exact-active-class="active">Tickets</RouterLink>
        <RouterLink to="/tickets/new" active-class="active">New Ticket</RouterLink>
        <RouterLink to="/import" active-class="active">Import</RouterLink>
      </nav>
    </header>

    <AlertBanner />

    <main class="app-main">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.brand {
  font-weight: 700;
  font-size: 1.1rem;
  text-decoration: none;
  color: var(--color-text);
}

.app-nav {
  display: flex;
  gap: 1.25rem;
}

.app-nav a {
  text-decoration: none;
  color: var(--color-text-muted);
  font-weight: 500;
  padding: 0.25rem 0;
  border-bottom: 2px solid transparent;
}

.app-nav a.active {
  color: var(--color-primary);
  border-bottom-color: var(--color-primary);
}

.app-main {
  flex: 1;
  width: 100%;
  max-width: 72rem;
  margin: 0 auto;
  padding: 1.5rem;
  box-sizing: border-box;
}

@media (max-width: 640px) {
  .app-header {
    flex-direction: column;
    align-items: flex-start;
  }
  .app-main {
    padding: 1rem;
  }
}
</style>
