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

    <div class="max-w-lg w-full bg-white dark:bg-slate-900/95 rounded-2xl shadow-xl dark:shadow-2xl dark:shadow-black/50 border border-slate-200 dark:border-slate-800 p-8 transition-colors duration-200">
      <!-- Header -->
      <div class="text-center mb-6">
        <div class="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-blue-600 dark:bg-blue-500 text-white mb-3 shadow-md dark:shadow-blue-500/25">
          <i class="pi pi-user-plus text-xl"></i>
        </div>
        <h1 class="text-2xl font-bold text-slate-900 dark:text-slate-100 tracking-tight">Регистрация в KSZ-DB</h1>
        <p class="text-xs text-slate-500 dark:text-slate-400 mt-1">Заполните данные для создания учетной записи сотрудника</p>
      </div>

      <!-- Success Screen after submission -->
      <div v-if="submittedSuccess" class="py-6 text-center flex flex-col items-center gap-4">
        <div class="w-16 h-16 rounded-full bg-emerald-100 dark:bg-emerald-950/70 text-emerald-600 dark:text-emerald-400 flex items-center justify-center text-3xl">
          <i class="pi pi-check-circle"></i>
        </div>
        <div>
          <h2 class="text-xl font-bold text-slate-800 dark:text-slate-100">Заявка успешно принята!</h2>
          <p class="text-sm text-slate-600 dark:text-slate-300 mt-2 max-w-sm">
            Ваш доступ проверяется администратором. Вы сможете войти в систему после того, как суперадминистратор активирует вашу учетную запись.
          </p>
        </div>
        <router-link to="/login" class="mt-4">
          <Button label="Перейти на страницу входа" icon="pi pi-arrow-left" severity="primary" />
        </router-link>
      </div>

      <!-- Registration Form -->
      <div v-else>
        <!-- Error Alert -->
        <div v-if="errorMessage" class="mb-4 p-3 bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800/70 text-rose-700 dark:text-rose-200 rounded-xl text-sm flex items-center gap-2">
          <i class="pi pi-exclamation-circle text-rose-600 dark:text-rose-400"></i>
          <span>{{ errorMessage }}</span>
        </div>

        <form @submit.prevent="handleRegister" class="flex flex-col gap-4">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300 mb-1">Имя пользователя (Логин) *</label>
              <InputText v-model="form.username" placeholder="ivanov" class="w-full text-sm" required />
            </div>

            <div>
              <label class="block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300 mb-1">ФИО сотрудника *</label>
              <InputText v-model="form.full_name" placeholder="Иванов Иван" class="w-full text-sm" required />
            </div>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300 mb-1">Email</label>
              <InputText v-model="form.email" type="email" placeholder="ivanov@ksz.kz" class="w-full text-sm" />
            </div>

            <div>
              <label class="block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300 mb-1">Телефон</label>
              <InputText v-model="form.phone" placeholder="+7 700 000 00 00" class="w-full text-sm" />
            </div>
          </div>

          <!-- Role selection -->
          <div>
            <label class="block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300 mb-1.5">Запрашиваемая роль *</label>
            <div class="grid grid-cols-2 gap-3 text-sm">
              <label
                class="flex flex-col p-3 rounded-xl border cursor-pointer transition"
                :class="form.role === 'MANAGER'
                  ? 'border-blue-500 bg-blue-50/50 dark:bg-blue-950/40 dark:border-blue-500'
                  : 'border-slate-200 hover:border-slate-300 dark:border-slate-700 dark:hover:border-slate-600 dark:bg-slate-800/40'"
              >
                <div class="flex items-center gap-2 font-semibold text-slate-800 dark:text-slate-100">
                  <input type="radio" value="MANAGER" v-model="form.role" class="text-blue-600" />
                  <span>Менеджер</span>
                </div>
                <span class="text-xs text-slate-500 dark:text-slate-400 mt-1">Создание и редактирование записей клиентов</span>
              </label>

              <label
                class="flex flex-col p-3 rounded-xl border cursor-pointer transition"
                :class="form.role === 'VIEWER'
                  ? 'border-blue-500 bg-blue-50/50 dark:bg-blue-950/40 dark:border-blue-500'
                  : 'border-slate-200 hover:border-slate-300 dark:border-slate-700 dark:hover:border-slate-600 dark:bg-slate-800/40'"
              >
                <div class="flex items-center gap-2 font-semibold text-slate-800 dark:text-slate-100">
                  <input type="radio" value="VIEWER" v-model="form.role" class="text-blue-600" />
                  <span>Наблюдатель</span>
                </div>
                <span class="text-xs text-slate-500 dark:text-slate-400 mt-1">Только просмотр, запуск и копирование данных</span>
              </label>
            </div>
          </div>

          <!-- Password & Confirm -->
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300 mb-1">Пароль *</label>
              <InputText v-model="form.password" type="password" placeholder="Минимум 6 символов" class="w-full text-sm font-mono" required />
            </div>

            <div>
              <label class="block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300 mb-1">Подтверждение *</label>
              <InputText v-model="form.password_confirm" type="password" placeholder="Повторите пароль" class="w-full text-sm font-mono" required />
            </div>
          </div>

          <Button
            type="submit"
            label="Отправить заявку на регистрацию"
            icon="pi pi-send"
            :loading="authStore.loading"
            class="w-full mt-2"
          />
        </form>

        <div class="mt-6 pt-4 border-t border-slate-200 dark:border-slate-800 text-center text-sm text-slate-500 dark:text-slate-400">
          Уже есть аккаунт?
          <router-link to="/login" class="text-blue-600 dark:text-blue-400 font-semibold hover:underline ml-1">
            Войти в систему
          </router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import InputText from 'primevue/inputtext'
import Button from 'primevue/button'
import { useAuthStore } from '../stores/auth'
import { useThemeStore } from '../stores/theme'

const authStore = useAuthStore()
const themeStore = useThemeStore()

const form = ref({
  username: '',
  full_name: '',
  email: '',
  phone: '',
  role: 'MANAGER',
  password: '',
  password_confirm: '',
})

const errorMessage = ref('')
const submittedSuccess = ref(false)

const handleRegister = async () => {
  errorMessage.value = ''
  if (form.value.password !== form.value.password_confirm) {
    errorMessage.value = 'Введенные пароли не совпадают.'
    return
  }

  const res = await authStore.register(form.value)
  if (res.success) {
    submittedSuccess.value = true
  } else {
    errorMessage.value = res.error
  }
}
</script>
