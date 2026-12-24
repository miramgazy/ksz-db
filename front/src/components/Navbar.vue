<template>
  <!-- Left Full-Height Vertical Icon Rail with Semi-Transparent Hover/Click Overlay Curtain -->
  <aside
    ref="sidebarRef"
    class="fixed left-0 top-0 bottom-0 z-50 flex flex-col border-r transition-[width,background-color,box-shadow] duration-200 ease-out overflow-hidden select-none"
    :class="isExpanded
      ? 'w-64 bg-white/50 dark:bg-slate-900/50 backdrop-blur-lg border-slate-200/60 dark:border-slate-700/50 shadow-2xl'
      : 'w-12 bg-white/50 dark:bg-slate-900/50 backdrop-blur-lg border-slate-200/60 dark:border-slate-800/50 shadow-xs'"
    @mouseenter="onSidebarEnter"
    @mouseleave="onSidebarLeave"
  >
    <!-- Header: Logo + Brand + Theme Toggle (when expanded) -->
    <div
      class="h-14 px-2 border-b border-slate-200/70 dark:border-slate-800/80 flex items-center justify-between gap-2 shrink-0 cursor-pointer"
      @click="onHeaderClick"
    >
      <div class="flex items-center gap-2.5 min-w-0">
        <div
          class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 transition-all duration-200"
          :class="showColors
            ? 'bg-blue-600 text-white shadow-xs'
            : 'bg-slate-200/70 dark:bg-slate-800/80 text-slate-500 dark:text-slate-400'"
          title="KSZ.DB — Навигация"
        >
          <i class="pi pi-database text-sm"></i>
        </div>
        <div
          class="flex flex-col min-w-0 transition-opacity duration-150"
          :class="isExpanded ? 'opacity-100' : 'opacity-0 pointer-events-none'"
        >
          <span class="font-bold text-slate-800 dark:text-slate-100 text-base leading-tight whitespace-nowrap">
            KSZ<span class="text-blue-600 dark:text-blue-400">.DB</span>
          </span>
          <span class="text-[10px] text-slate-400 dark:text-slate-500 font-medium uppercase tracking-wider whitespace-nowrap">
            Навигация
          </span>
        </div>
      </div>

      <!-- Theme Toggle in Sidebar Header (visible when expanded) -->
      <div
        class="shrink-0 transition-opacity duration-150"
        :class="isExpanded ? 'opacity-100' : 'opacity-0 pointer-events-none'"
        @click.stop
      >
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
    </div>

    <!-- Navigation Links -->
    <nav class="flex-1 overflow-y-auto overflow-x-hidden px-2 py-3 flex flex-col gap-1.5">
      <router-link
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        class="relative flex items-center justify-between rounded-lg p-0 transition-all group"
        :class="[
          isExpanded ? 'pr-2.5' : '',
          isRouteActive(item.to)
            ? (showColors
                ? 'bg-blue-500/15 dark:bg-blue-500/25 text-blue-700 dark:text-blue-200 ring-1 ring-blue-300/60 dark:ring-blue-500/40'
                : 'bg-slate-200/60 dark:bg-slate-800/70 text-slate-700 dark:text-slate-200')
            : 'text-slate-800 dark:text-slate-100 hover:text-slate-950 dark:hover:text-white hover:bg-white/45 dark:hover:bg-slate-800/45'
        ]"
        :title="!isExpanded ? item.label : ''"
        @click="onNavClick"
      >
        <span class="flex items-center gap-3 min-w-0">
          <span
            class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 transition-all duration-200 relative"
            :class="isRouteActive(item.to)
              ? (showColors
                  ? 'bg-blue-600 text-white shadow-2xs'
                  : 'bg-slate-200/80 dark:bg-slate-800 text-slate-600 dark:text-slate-300')
              : (showColors
                  ? 'bg-slate-100/90 dark:bg-slate-800/90 group-hover:bg-white dark:group-hover:bg-slate-700'
                  : 'bg-transparent text-slate-400 dark:text-slate-500')"
          >
            <i
              :class="[
                item.icon,
                'text-xs transition-colors duration-200',
                showColors
                  ? (isRouteActive(item.to) ? 'text-white' : item.iconClass)
                  : (isRouteActive(item.to) ? 'text-slate-600 dark:text-slate-300' : 'text-slate-400 dark:text-slate-500')
              ]"
            ></i>
            <!-- Pending dot when collapsed -->
            <span
              v-if="!isExpanded && item.badge && item.badge > 0"
              class="absolute -top-0.5 -right-0.5 w-2 h-2 rounded-full ring-2 ring-white dark:ring-slate-900 transition-colors duration-200"
              :class="showColors ? 'bg-rose-500' : 'bg-slate-400 dark:bg-slate-500'"
            ></span>
          </span>
          <span
            class="text-sm font-medium whitespace-nowrap truncate transition-opacity duration-150"
            :class="isExpanded ? 'opacity-100' : 'opacity-0 pointer-events-none'"
          >
            {{ item.label }}
          </span>
        </span>

        <Badge
          v-if="isExpanded && item.badge && item.badge > 0"
          :value="item.badge"
          severity="danger"
          size="small"
          class="shrink-0"
        />
      </router-link>
    </nav>

    <!-- Bottom Footer: Theme (collapsed) + User Info & Logout -->
    <div class="p-2 border-t border-slate-200/50 dark:border-slate-700/50 bg-white/20 dark:bg-slate-950/20 flex flex-col gap-1.5 shrink-0">
      <!-- Compact theme toggle icon when rail is collapsed -->
      <button
        v-if="!isExpanded"
        type="button"
        class="w-8 h-8 rounded-lg flex items-center justify-center hover:bg-slate-100/70 dark:hover:bg-slate-800/70 transition-colors duration-200 cursor-pointer"
        :class="showColors ? 'text-amber-500 dark:text-amber-300' : 'text-slate-400 dark:text-slate-500'"
        :title="themeStore.isDark ? 'Переключить на светлую тему' : 'Переключить на тёмную тему'"
        @click="themeStore.toggleTheme"
      >
        <i :class="themeStore.isDark ? 'pi pi-sun text-xs' : 'pi pi-moon text-xs'"></i>
      </button>

      <!-- User Row / Compact Logout -->
      <div class="flex items-center justify-between gap-2 min-w-0">
        <button
          v-if="!isExpanded"
          type="button"
          class="w-8 h-8 rounded-lg flex items-center justify-center hover:bg-rose-50/70 dark:hover:bg-rose-950/50 transition-colors duration-200 cursor-pointer"
          :class="showColors ? 'text-rose-500' : 'text-slate-400 dark:text-slate-500'"
          :title="`Выйти (${authStore.userDisplayName})`"
          @click="authStore.logout()"
        >
          <i class="pi pi-sign-out text-xs"></i>
        </button>

        <template v-else>
          <div class="flex items-center gap-2.5 min-w-0 pl-0.5">
            <div class="w-8 h-8 rounded-lg bg-slate-200/80 dark:bg-slate-800 text-slate-700 dark:text-slate-200 flex items-center justify-center font-bold text-xs shrink-0 uppercase">
              {{ userInitial }}
            </div>
            <div class="min-w-0">
              <div class="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                {{ authStore.userDisplayName }}
              </div>
              <div class="text-[10px] uppercase font-bold tracking-wider truncate" :class="roleColor">
                {{ roleLabel }}
              </div>
            </div>
          </div>
          <Button
            icon="pi pi-sign-out"
            text
            rounded
            size="small"
            severity="danger"
            title="Выйти из системы"
            class="shrink-0"
            @click="authStore.logout()"
          />
        </template>
      </div>
    </div>
  </aside>

  <!-- Floating Right Curtain & Quick Tools Panel (Quick AnyDesk, Password Generator, Agent Status) -->
  <QuickToolsWidget />

  <!-- Floating Right-Edge Table Scroll Controls (Top / Bottom) -->
  <TableScrollRail />
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import Badge from 'primevue/badge'
import Button from 'primevue/button'
import { useAuthStore } from '../stores/auth'
import { useThemeStore } from '../stores/theme'
import { usersApi } from '../api/users'
import QuickToolsWidget from './QuickToolsWidget.vue'
import TableScrollRail from './TableScrollRail.vue'

const route = useRoute()
const authStore = useAuthStore()
const themeStore = useThemeStore()

const sidebarRef = ref(null)
const isExpanded = ref(false)
const isHovered = ref(false)
const showColors = computed(() => isExpanded.value || isHovered.value)
const pendingCount = ref(0)
let openTimer = null
let closeTimer = null

const clearTimers = () => {
  if (openTimer) {
    clearTimeout(openTimer)
    openTimer = null
  }
  if (closeTimer) {
    clearTimeout(closeTimer)
    closeTimer = null
  }
}

const onSidebarEnter = () => {
  isHovered.value = true
  clearTimers()
  if (!isExpanded.value) {
    openTimer = setTimeout(() => {
      isExpanded.value = true
    }, 250)
  }
}

const onSidebarLeave = () => {
  isHovered.value = false
  clearTimers()
  closeTimer = setTimeout(() => {
    isExpanded.value = false
  }, 180)
}

const onHeaderClick = () => {
  clearTimers()
  isExpanded.value = !isExpanded.value
}

const onNavClick = () => {
  clearTimers()
  isExpanded.value = false
}

const handleClickOutside = (e) => {
  if (!isExpanded.value) return
  if (sidebarRef.value && !sidebarRef.value.contains(e.target)) {
    clearTimers()
    isExpanded.value = false
  }
}

const handleKeydown = (e) => {
  if (e.key === 'Escape' && isExpanded.value) {
    clearTimers()
    isExpanded.value = false
  }
}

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
  clearTimers()
  isExpanded.value = false
})

const userInitial = computed(() => {
  const name = (authStore.userDisplayName || 'U').trim()
  return name.charAt(0).toUpperCase() || 'U'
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
  window.addEventListener('click', handleClickOutside)
  window.addEventListener('keydown', handleKeydown)
  if (authStore.isSuperAdmin) {
    try {
      const res = await usersApi.getUsers({ registration_status: 'PENDING' })
      pendingCount.value = res.data.count ?? res.data.results?.length ?? 0
    } catch (e) {
      // Ignore
    }
  }
})

onUnmounted(() => {
  clearTimers()
  window.removeEventListener('click', handleClickOutside)
  window.removeEventListener('keydown', handleKeydown)
})
</script>
