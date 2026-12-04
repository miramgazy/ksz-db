<template>
  <div class="relative min-h-screen flex items-center justify-center bg-slate-100 dark:bg-slate-950 dark:bg-[radial-gradient(ellipse_at_top,_rgba(37,99,235,0.16),_transparent_60%)] p-4 transition-colors duration-200">
    <!-- Theme Toggle Button (top-right) -->
    <div class="fixed top-4 right-4 z-10">
      <button
        type="button"
        @click="themeStore.toggleTheme"
        :title="themeStore.isDark ? 'Переключить на светлую тему' : 'Переключить на тёмную тему'"
        class="inline-flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold border transition cursor-pointer shadow-sm bg-white/90 hover:bg-white text-slate-700 border-slate-200 dark:bg-slate-900/90 dark:hover:bg-slate-800 dark:text-slate-200 dark:border-slate-700/80 backdrop-blur-sm"
      >
        <i :class="themeStore.isDark ? 'pi pi-sun text-amber-400' : 'pi pi-moon text-indigo-600'" class="text-sm"></i>
        <span>{{ themeStore.isDark ? 'Светлая' : 'Тёмная' }}</span>
      </button>
    </div>

    <div class="max-w-md w-full bg-white dark:bg-slate-900/95 rounded-2xl shadow-xl dark:shadow-2xl dark:shadow-black/50 border border-slate-200 dark:border-slate-800 p-8 transition-colors duration-200">
      <!-- Header -->
      <div class="text-center mb-8">
        <div class="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-blue-600 dark:bg-blue-500 text-white mb-4 shadow-md dark:shadow-blue-500/25">
          <i class="pi pi-database text-2xl"></i>
        </div>
        <h1 class="text-2xl font-bold text-slate-900 dark:text-slate-100 tracking-tight">Вход в систему KSZ-DB</h1>
        <p class="text-sm text-slate-500 dark:text-slate-400 mt-1">База клиентов и технической поддержки iiko</p>
      </div>

      <!-- Error / Notice Alert -->
      <div
        v-if="errorMessage"
        class="mb-6 p-4 rounded-xl text-sm border flex items-start gap-3"
        :class="isPendingError
          ? 'bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/50 dark:text-amber-200 dark:border-amber-800/70'
          : 'bg-rose-50 text-rose-800 border-rose-200 dark:bg-rose-950/50 dark:text-rose-200 dark:border-rose-800/70'"
      >
        <i
          :class="isPendingError
            ? 'pi pi-clock text-amber-600 dark:text-amber-400'
            : 'pi pi-exclamation-circle text-rose-600 dark:text-rose-400'"
          class="text-lg mt-0.5 shrink-0"
        ></i>
        <div>
          <div class="font-semibold">{{ isPendingError ? 'Доступ проверяется' : 'Ошибка авторизации' }}</div>
          <div>{{ errorMessage }}</div>
        </div>
      </div>

      <!-- Login Form -->
      <form @submit.prevent="handleLogin" class="flex flex-col gap-4">
        <div>
          <label class="block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300 mb-1.5">Имя пользователя или Email</label>
          <div class="w-full">
            <InputText
              v-model="username"
              placeholder="Введите логин"
              class="w-full text-sm"
              autocomplete="username"
              autofocus
              required
            />
          </div>
        </div>

        <div>
          <label class="block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300 mb-1.5">Пароль</label>
          <div class="relative flex items-center w-full">
            <InputText
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              placeholder="Введите пароль"
              class="w-full text-sm font-mono !pr-10"
              autocomplete="current-password"
              required
            />
            <button
              type="button"
              tabindex="-1"
              @click="showPassword = !showPassword"
              :title="showPassword ? 'Скрыть пароль' : 'Показать пароль'"
              class="absolute right-3 text-slate-400 hover:text-slate-600 dark:text-slate-500 dark:hover:text-slate-200 transition cursor-pointer"
            >
              <i :class="showPassword ? 'pi pi-eye-slash' : 'pi pi-eye'" class="text-sm"></i>
            </button>
          </div>
        </div>

        <Button
          type="submit"
          label="Войти в систему"
          icon="pi pi-sign-in"
          :loading="authStore.loading"
          class="w-full mt-2"
        />
      </form>

      <!-- Registration link -->
      <div class="mt-8 pt-6 border-t border-slate-200 dark:border-slate-800 text-center text-sm text-slate-500 dark:text-slate-400">
        Нет учетной записи?
        <router-link to="/register" class="text-blue-600 dark:text-blue-400 font-semibold hover:underline ml-1">
          Подать заявку на регистрацию
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import InputText from 'primevue/inputtext'
import Button from 'primevue/button'
import { useAuthStore } from '../stores/auth'
import { useThemeStore } from '../stores/theme'

const router = useRouter()
const authStore = useAuthStore()
const themeStore = useThemeStore()

const username = ref('')
const password = ref('')
const showPassword = ref(false)
const errorMessage = ref('')

const isPendingError = computed(() => {
  return errorMessage.value.toLowerCase().includes('ожидает') ||
         errorMessage.value.toLowerCase().includes('проверяется')
})

const handleLogin = async () => {
  errorMessage.value = ''
  const res = await authStore.login(username.value, password.value)
  if (res.success) {
    router.push('/')
  } else {
    errorMessage.value = res.error
  }
}
</script>
