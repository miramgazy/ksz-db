<template>
  <!-- Floating Left Sidebar Trigger Tab (no top header bar) -->
  <button
    v-show="!sidebarVisible"
    type="button"
    class="fixed left-0 top-16 z-40 flex flex-col items-center justify-center gap-1.5 w-8 py-3 rounded-r-xl bg-white/95 dark:bg-slate-900/95 text-slate-600 dark:text-slate-300 hover:text-blue-600 dark:hover:text-blue-400 hover:w-9 border border-l-0 border-slate-200 dark:border-slate-700 shadow-lg backdrop-blur-xs transition-all cursor-pointer group"
    title="Открыть меню навигации"
    aria-label="Открыть меню навигации"
    @click="sidebarVisible = true"
  >
    <i class="pi pi-bars text-xs font-bold group-hover:translate-x-0.5 transition-transform"></i>
    <span
      v-if="authStore.isSuperAdmin && pendingCount > 0"
      class="w-2 h-2 rounded-full bg-rose-500 ring-2 ring-white dark:ring-slate-900"
      :title="`Ожидают подтверждения: ${pendingCount}`"
    ></span>
  </button>

  <!-- Collapsible Left Sidebar Drawer -->
  <Drawer
    v-model:visible="sidebarVisible"
    position="left"
    class="!w-72"
    :pt="{
      root: { class: 'bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800' },
      header: { class: '!px-4 !py-3.5 border-b border-slate-200 dark:border-slate-800 gap-1' },
      content: { class: '!p-0 flex flex-col h-full' }
    }"
  >
    <template #header>
      <div class="flex items-center justify-between w-full pr-1">
        <router-link
          to="/"
          class="flex items-center gap-2.5 group"
          @click="sidebarVisible = false"
        >
          <div class="w-8 h-8 rounded-lg bg-blue-600 text-white flex items-center justify-center shadow-xs">
            <i class="pi pi-database text-sm"></i>
          </div>
          <div class="flex flex-col">
            <span class="font-bold text-slate-800 dark:text-slate-100 text-base leading-tight group-hover:text-blue-600 dark:group-hover:text-blue-400 transition">
              KSZ<span class="text-blue-600 dark:text-blue-400">.DB</span>
            </span>
            <span class="text-[10px] text-slate-400 dark:text-slate-500 font-medium uppercase tracking-wider">
              Навигация
            </span>
          </div>
        </router-link>

        <!-- Theme Toggle placed next to sidebar close button -->
        <Button
          :icon="themeStore.isDark ? 'pi pi-sun' : 'pi pi-moon'"
          text
          rounded
          severity="secondary"
          size="small"
          :title="themeStore.isDark ? 'Переключить на светлую тему' : 'Переключить на тёмную тему'"
          @click="themeStore.toggleTheme"
        />
      </div>
    </template>

    <div class="flex-1 overflow-y-auto px-3 py-4 flex flex-col gap-1">
      <router-link
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        class="flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition-all group"
        :class="isRouteActive(item.to)
          ? 'bg-blue-50 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 shadow-2xs ring-1 ring-blue-200/70 dark:ring-blue-800/60'
          : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800/80'"
        @click="sidebarVisible = false"
      >
        <span class="flex items-center gap-3 min-w-0">
          <span
            class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 transition"
            :class="isRouteActive(item.to)
              ? 'bg-blue-600 text-white shadow-2xs'
              : 'bg-slate-100 dark:bg-slate-800 group-hover:bg-white dark:group-hover:bg-slate-700'"
          >
            <i :class="[item.icon, isRouteActive(item.to) ? 'text-white' : item.iconClass, 'text-xs']"></i>
          </span>
          <span class="truncate">{{ item.label }}</span>
        </span>
        <Badge v-if="item.badge && item.badge > 0" :value="item.badge" severity="danger" size="small" />
      </router-link>
    </div>

    <!-- Sidebar Footer: User Info & Logout -->
    <div class="p-3 border-t border-slate-200 dark:border-slate-800 bg-slate-50/80 dark:bg-slate-950/50">
      <div class="flex items-center justify-between px-1">
        <div class="min-w-0">
          <div class="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
            {{ authStore.userDisplayName }}
          </div>
          <div class="text-[10px] uppercase font-bold tracking-wider" :class="roleColor">
            {{ roleLabel }}
          </div>
        </div>
        <Button
          icon="pi pi-sign-out"
          label="Выход"
          text
          size="small"
          severity="danger"
          class="!text-xs shrink-0"
          @click="authStore.logout()"
        />
      </div>
    </div>
  </Drawer>

  <!-- Floating Right Arrow & Quick Tools Panel (Quick AnyDesk, Password Generator, Agent Status) -->
  <QuickToolsWidget />
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import Badge from 'primevue/badge'
import Button from 'primevue/button'
import Drawer from 'primevue/drawer'
import { useAuthStore } from '../stores/auth'
import { useThemeStore } from '../stores/theme'
import { usersApi } from '../api/users'
import QuickToolsWidget from './QuickToolsWidget.vue'

const route = useRoute()
const authStore = useAuthStore()
const themeStore = useThemeStore()

const sidebarVisible = ref(false)
const pendingCount = ref(0)

const navItems = computed(() => {
  const items = [
    {
      to: '/dashboard',
      label: 'Дашборд',
      icon: 'pi pi-chart-bar',
      iconClass: 'text-indigo-600 dark:text-indigo-400',
    },
    {
      to: '/',
      label: 'Заведения',
      icon: 'pi pi-building',
      iconClass: 'text-blue-600 dark:text-blue-400',
    },
    {
      to: '/anydesk',
      label: 'Все AnyDesk',
      icon: 'pi pi-desktop',
      iconClass: 'text-rose-500 dark:text-rose-400',
    },
    {
      to: '/webkassa',
      label: 'WebKassa',
      icon: 'pi pi-globe',
      iconClass: 'text-sky-500 dark:text-sky-400',
    },
    {
      to: '/services',
      label: 'ИТС и Доп',
      icon: 'pi pi-shield',
      iconClass: 'text-emerald-600 dark:text-emerald-400',
    },
    {
      to: '/distributions',
      label: 'Дистрибутивы iiko',
      icon: 'pi pi-download',
      iconClass: 'text-amber-600 dark:text-amber-400',
    },
  ]

  if (authStore.isSuperAdmin) {
    items.push({
      to: '/users',
      label: 'Пользователи',
      icon: 'pi pi-users',
      iconClass: 'text-purple-600 dark:text-purple-400',
      badge: pendingCount.value,
    })
  }

  return items
})

const isRouteActive = (path) => {
  if (path === '/') return route.path === '/'
  return route.path === path || route.path.startsWith(`${path}/`)
}

watch(() => route.path, () => {
  sidebarVisible.value = false
})

const roleLabel = computed(() => {
  if (authStore.isSuperAdmin) return 'Суперадмин'
  if (authStore.isManager) return 'Менеджер'
  return 'Наблюдатель'
})

const roleColor = computed(() => {
  if (authStore.isSuperAdmin) return 'text-purple-600 dark:text-purple-400'
  if (authStore.isManager) return 'text-blue-600 dark:text-blue-400'
  return 'text-amber-600 dark:text-amber-400'
})

onMounted(async () => {
  if (authStore.isSuperAdmin) {
    try {
      const res = await usersApi.getUsers({ registration_status: 'PENDING' })
      pendingCount.value = res.data.count ?? res.data.results?.length ?? 0
    } catch (e) {
      // Ignore
    }
  }
})
</script>
