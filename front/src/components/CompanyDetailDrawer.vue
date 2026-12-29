<template>
  <Drawer
    v-model:visible="visible"
    position="right"
    class="glass-drawer !w-full md:!w-[640px] lg:!w-[760px] 2xl:!w-[880px]"
    :pt="{
      mask: { class: '!bg-slate-950/20' }
    }"
  >
    <template #header>
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-blue-100 dark:bg-blue-950/80 text-blue-700 dark:text-blue-300 flex items-center justify-center font-bold text-lg">
          <i class="pi pi-building"></i>
        </div>
        <div>
          <div v-if="!company?.id || isCopyMode">
            <h2 class="text-lg font-bold text-slate-900 dark:text-slate-100 leading-tight">
              {{ isCopyMode ? `Создание копии: ${company?.place_name}` : 'Создание нового заведения' }}
            </h2>
            <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              {{ isCopyMode ? 'Проверьте реквизиты копии и нажмите «Создать запись» для добавления в базу' : 'Заполните реквизиты для добавления в базу данных' }}
            </p>
          </div>
          <div v-else>
            <div class="flex flex-wrap items-center gap-2">
              <div class="inline-flex items-center gap-1">
                <h2 class="text-lg font-bold text-slate-900 dark:text-slate-100 leading-tight">{{ company?.place_name }}</h2>
                <button
                  v-if="company?.place_name"
                  type="button"
                  @click.stop="copyPlaceName"
                  :title="placeNameCopied ? 'Скопировано!' : 'Скопировать название заведения'"
                  class="inline-flex items-center justify-center w-7 h-7 rounded-lg transition cursor-pointer shrink-0"
                  :class="placeNameCopied
                    ? 'text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/60'
                    : 'text-slate-400 hover:text-blue-600 dark:hover:text-blue-400 hover:bg-blue-50 dark:hover:bg-slate-800'"
                >
                  <i :class="['text-xs', placeNameCopied ? 'pi pi-check' : 'pi pi-copy']"></i>
                </button>
              </div>
              <!-- Status Badge: Активный / Неактивный -->
              <Tag
                :value="company?.status ? 'Активный' : 'Неактивный'"
                :severity="company?.status ? 'success' : 'danger'"
                :title="getStatusTooltip(company)"
                :icon="!company?.status ? 'pi pi-info-circle' : undefined"
                class="!text-[11px] cursor-help"
              />
              <!-- System Badge: iiko / Rosta -->
              <Tag
                :value="company?.software_type || 'iiko'"
                :severity="company?.software_type === 'ROSTA' ? 'warn' : 'info'"
                class="!text-[10px]"
              />
              <!-- Node Type Badge: Chain / RMS -->
              <Tag
                v-if="company?.node_type === 'CHAIN'"
                :value="`iikoChain [CO] (${company?.branches_count || 0})`"
                severity="help"
                class="!text-[10px]"
              />
              <Tag
                v-else-if="company?.parent_chain_name"
                :value="`RMS ↳ ${company?.parent_chain_name}`"
                severity="secondary"
                class="!text-[10px]"
              />
              <!-- ITS Badge in Header -->
              <Tag
                v-if="company?.helpdesk_its === 'Да'"
                value="ИТС Сопровождение"
                severity="success"
                class="!text-[10px] !bg-emerald-600 !text-white font-bold"
                icon="pi pi-shield"
              />
            </div>
            <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5 flex flex-wrap items-center gap-1.5">
              <span>{{ company?.company_name || 'Юр. лицо не указано' }}</span>
              <span v-if="company?.bin" class="font-mono text-slate-600 dark:text-slate-300 bg-slate-100 dark:bg-slate-800 px-1 py-0.2 rounded text-[11px] font-semibold" title="БИН / ИИН">БИН: {{ company.bin }}</span>
              <span>•</span>
              <span class="font-medium text-slate-700 dark:text-slate-300">{{ company?.city || 'Город не указан' }}</span>
              <span>•</span>
              <span class="font-medium text-indigo-700 dark:text-indigo-400">Департамент: {{ company?.department || 'Запад' }}</span>
              <template v-if="company?.id">
                <span class="text-slate-400">•</span>
                <span
                  class="inline-flex items-center gap-1 text-slate-600 dark:text-slate-300 font-medium"
                  :title="company?.launch_date ? 'Дата запуска заведения (используется в аналитике дашборда)' : 'Дата запуска не указана (можно задать в редактировании)'"
                >
                  <i class="pi pi-calendar text-[11px] text-blue-600 dark:text-blue-400"></i>
                  Запуск:
                  <span v-if="company?.launch_date" class="font-bold text-slate-800 dark:text-slate-200">{{ formatDate(company.launch_date) }}</span>
                  <span v-else class="italic text-slate-400 dark:text-slate-500">не указана</span>
                </span>
              </template>
            </p>
          </div>
        </div>
      </div>
    </template>

    <div v-if="loading" class="flex justify-center items-center py-20 text-slate-400">
      <i class="pi pi-spin pi-spinner text-3xl"></i>
    </div>

    <div v-else-if="company" class="flex flex-col gap-6 py-2">
      <!-- Quick Operational Action Buttons -->
      <div v-if="company?.id && !isEditing" class="p-4 bg-slate-100 dark:bg-slate-800/80 rounded-xl border border-slate-200 dark:border-slate-700">
        <div class="text-xs font-bold uppercase text-slate-500 dark:text-slate-400 mb-2.5 tracking-wider">Быстрые действия и запуск:</div>
        <div class="flex flex-wrap gap-2">
          <!-- BackOffice launch (for iiko) -->
          <Button
            v-if="company.software_type !== 'ROSTA'"
            label="Запустить BackOffice"
            icon="pi pi-play"
            severity="primary"
            size="small"
            @click="handleLaunchBackoffice"
          />

          <!-- Insert into ClearBat SQLite (for iiko) -->
          <Button
            v-if="company.software_type !== 'ROSTA'"
            label="Внести в ClearBat"
            icon="pi pi-database"
            severity="help"
            size="small"
            @click="handleInsertClearbat"
          />

          <!-- Update license -->
          <Button
            v-if="company.software_type !== 'ROSTA'"
            label="Обновить лицензию"
            icon="pi pi-sync"
            severity="secondary"
            size="small"
            :loading="updatingLicense"
            @click="handleLaunchLicense"
          />

          <!-- View current licenses -->
          <Button
            v-if="company.software_type !== 'ROSTA'"
            label="Текущие лицензии"
            :icon="company.last_license_error ? 'pi pi-exclamation-triangle' : 'pi pi-id-card'"
            :severity="licenseButtonSeverity"
            outlined
            size="small"
            :title="getLicenseTooltip(company)"
            @click="licenseDialogVisible = true"
          />

          <!-- iikoWeb link -->
          <Button
            v-if="company.software_type !== 'ROSTA'"
            label="iikoWeb"
            icon="pi pi-globe"
            severity="info"
            outlined
            size="small"
            @click="openIikoWeb"
          />

          <!-- Server link with auto-copy password, live contour indicator & inline re-check button -->
          <div
            v-if="company.software_type !== 'ROSTA'"
            class="inline-flex items-stretch rounded-md border overflow-hidden transition-all"
            :class="serverSplitContainerClass"
          >
            <button
              type="button"
              class="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-sm font-medium transition cursor-pointer"
              :class="serverSplitMainBtnClass"
              :title="serverButtonTooltip"
              @click="openServer"
            >
              <i :class="['text-xs', serverButtonIcon]"></i>
              <span>Server</span>
            </button>
            <button
              type="button"
              class="inline-flex items-center justify-center px-2 border-l transition cursor-pointer disabled:opacity-60 disabled:cursor-wait"
              :class="serverSplitRefreshBtnClass"
              :disabled="serverStatus === 'checking'"
              title="Перепроверить доступность сервера"
              @click.stop="checkServerAvailability(company, { force: true })"
            >
              <i :class="['pi pi-refresh text-[11px]', serverStatus === 'checking' ? 'pi-spin' : '']"></i>
            </button>
          </div>

          <!-- Partners Portal: direct client card if pp_id exists, else clients list with auto-copy UID -->
          <Button
            v-if="company.software_type !== 'ROSTA'"
            label="Partners Portal"
            icon="pi pi-user"
            severity="secondary"
            outlined
            size="small"
            :title="company.pp_id ? `Открыть карточку клиента в Partners Portal (ID: ${company.pp_id})` : 'Открыть Partners Portal и скопировать UID'"
            @click="openPartnersPortal"
          />

          <!-- BG Image (CRM background image link) -->
          <Button
            v-if="company.crm_id"
            label="BG Image"
            icon="pi pi-image"
            severity="secondary"
            outlined
            size="small"
            title="Открыть BG Image"
            @click="openBgImage"
          />
        </div>
      </div>

      <!-- Mode Switch: View vs Edit (Sticky when scrolling) -->
      <div
        class="flex justify-between items-center border-b border-slate-200 dark:border-slate-700 pb-2.5 sticky top-0 bg-white/95 dark:bg-slate-900/95 backdrop-blur-xs z-20 py-2 -mt-2 transition-all"
        :class="{ 'shadow-xs': isEditing }"
      >
        <h3 class="text-sm font-bold uppercase tracking-wider text-slate-700 dark:text-slate-200 flex items-center gap-2">
          <span>{{ isCopyMode ? 'Создание копии заведения' : (!company?.id ? 'Параметры нового заведения' : (isEditing ? 'Редактирование реквизитов' : 'Реквизиты заведения')) }}</span>
          <Tag v-if="isCopyMode" value="Копия" severity="info" class="!text-[10px]" />
          <Tag v-else-if="isEditing" value="Режим правки" severity="warn" class="!text-[10px]" />
        </h3>
        <div v-if="authStore.canEdit">
          <div v-if="!isEditing && company?.id" class="flex items-center gap-1.5">
            <Button
              label="Создать копию"
              icon="pi pi-copy"
              size="small"
              severity="secondary"
              text
              title="Создать копию этого заведения с аналогичными свойствами"
              @click="startCopy"
            />
            <Button
              label="Редактировать"
              icon="pi pi-pencil"
              size="small"
              text
              @click="startEdit"
            />
          </div>
          <div v-else class="flex items-center gap-2">
            <Button label="Отмена" severity="secondary" size="small" text @click="cancelEdit" />
            <Button
              :label="isCopyMode ? 'Создать запись' : 'Сохранить'"
              icon="pi pi-check"
              size="small"
              severity="success"
              :loading="saving"
              @click="saveEdit"
            />
          </div>
        </div>
      </div>

      <!-- View Mode: Credentials & Properties with 1-Click Copy -->
      <div v-if="!isEditing" class="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
        <!-- Deactivation Info Banner (when company is inactive) -->
        <div
          v-if="company && !company.status"
          class="col-span-1 md:col-span-2 p-3.5 rounded-lg border border-rose-200 dark:border-rose-900/60 bg-rose-50/80 dark:bg-rose-950/40 text-xs flex flex-col gap-1.5 shadow-2xs"
        >
          <div class="flex items-center justify-between text-rose-800 dark:text-rose-300 font-bold uppercase tracking-wide">
            <span class="flex items-center gap-1.5">
              <i class="pi pi-exclamation-triangle text-rose-600 text-sm"></i>
              Заведение деактивировано
            </span>
            <span v-if="company?.deactivation_date" class="font-mono text-xs normal-case text-rose-700 dark:text-rose-400">
              Дата деактивации: <strong>{{ formatDate(company.deactivation_date) }}</strong>
            </span>
          </div>
          <div v-if="company?.deactivation_comment" class="text-rose-900 dark:text-rose-200 mt-1 bg-white/70 dark:bg-slate-900/60 p-2 rounded border border-rose-200/60 dark:border-rose-900/40">
            <span class="font-semibold text-rose-950 dark:text-rose-300">Комментарий: </span>
            <span class="whitespace-pre-wrap">{{ company.deactivation_comment }}</span>
          </div>
        </div>

        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg">
          <div class="text-xs text-slate-500 dark:text-slate-400 font-medium">Сервер / IP:</div>
          <div class="mt-0.5">
            <QuickCopyBtn :text="company.server_name" label="Сервер" />
            <span v-if="company.port_number && company.port_number !== '443'" class="text-xs text-slate-400 font-mono">:{{ company.port_number }}</span>
          </div>
        </div>

        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg">
          <div class="text-xs text-slate-500 dark:text-slate-400 font-medium">CRM ID / UID:</div>
          <div class="flex items-center gap-2 mt-0.5 flex-wrap">
            <QuickCopyBtn :text="company.crm_id" label="CRM ID" />
            <span class="text-slate-300 dark:text-slate-600">|</span>
            <QuickCopyBtn :text="company.uid" label="UID" />
          </div>
          <div v-if="company.software_type !== 'ROSTA'" class="mt-1.5 pt-1.5 border-t border-slate-100 dark:border-slate-700/70 flex items-center gap-1.5 text-xs">
            <span class="text-slate-500 dark:text-slate-400 font-medium">Partners Portal ID:</span>
            <QuickCopyBtn v-if="company.pp_id" :text="company.pp_id" label="Partners Portal ID" />
            <span v-else class="text-slate-400 dark:text-slate-500 font-mono">—</span>
          </div>
        </div>

        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg">
          <div class="text-xs text-slate-500 dark:text-slate-400 font-medium">Логин администратора:</div>
          <div class="mt-0.5">
            <QuickCopyBtn :text="company.system_admin_name" label="Логин" />
          </div>
        </div>

        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg">
          <div class="text-xs text-slate-500 dark:text-slate-400 font-medium flex justify-between">
            <span>Пароль администратора:</span>
            <button
              type="button"
              class="text-xs text-blue-600 dark:text-blue-400 hover:underline cursor-pointer"
              @click="showPassword = !showPassword"
            >
              {{ showPassword ? 'Скрыть' : 'Показать' }}
            </button>
          </div>
          <div class="mt-0.5 flex items-center gap-1 font-mono">
            <QuickCopyBtn
              :text="company.system_admin_password"
              label="Пароль администратора"
            >
              {{ showPassword ? (company.system_admin_password || '—') : '••••••••' }}
            </QuickCopyBtn>
          </div>
        </div>

        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg">
          <div class="text-xs text-slate-500 dark:text-slate-400 font-medium">Тип узла:</div>
          <div class="mt-0.5 font-semibold text-slate-800 dark:text-slate-100 flex items-center gap-2">
            <Tag
              :value="company.node_type === 'CHAIN' ? 'Chain' : 'RMS'"
              :severity="company.node_type === 'CHAIN' ? 'help' : 'info'"
              class="!text-xs font-bold"
            />
            <span v-if="company.node_type === 'CHAIN' && company.branches_count" class="text-xs text-slate-500 dark:text-slate-400 font-normal">
              ({{ company.branches_count }} филиалов)
            </span>
            <span v-else-if="company.parent_chain_name" class="text-xs text-indigo-700 dark:text-indigo-400 font-medium">
              ↳ {{ company.parent_chain_name }}
            </span>
          </div>
        </div>

        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg flex items-center justify-between">
          <div>
            <div class="text-xs text-slate-500 dark:text-slate-400 font-medium">Лицензия & Версия:</div>
            <div class="mt-0.5 font-semibold text-slate-800 dark:text-slate-100 flex items-center gap-1.5 flex-wrap">
              <span>{{ company.licence_type || '—' }}</span>
              <i
                v-if="company.requires_tech_access"
                class="pi pi-key text-[10px] text-slate-400 dark:text-slate-500 cursor-help"
                title="Требуется технический доступ (Partners Portal)"
              ></i>
              <span>•</span>
              <span>{{ company.iiko_version || '—' }}</span>
            </div>
          </div>
          <Button
            v-if="company.software_type !== 'ROSTA' && company.iiko_version"
            icon="pi pi-copy"
            label="Дистрибутив"
            text
            size="small"
            class="!text-xs"
            :class="company.distribution_link ? 'text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 hover:bg-blue-50 dark:hover:bg-slate-800' : 'text-red-500 dark:text-red-400 hover:text-red-700 dark:hover:text-red-300 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900/50 hover:bg-red-100 dark:hover:bg-red-900/60'"
            :title="company.distribution_link ? `Скопировать ссылку на дистрибутив (${company.iiko_version})` : `Для версии '${company.iiko_version}' нет ссылки на скачивание в реестре дистрибутивов`"
            @click="copyDistributionLink(company)"
          />
        </div>

        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg">
          <div class="text-xs text-slate-500 dark:text-slate-400 font-medium">Компания / Юр. лицо:</div>
          <div class="mt-0.5 font-semibold text-slate-800 dark:text-slate-100 flex items-center justify-between gap-2">
            <span class="truncate" :title="company.company_name">{{ company.company_name || '—' }}</span>
            <span v-if="company.bin" class="text-xs font-mono font-medium text-slate-600 dark:text-slate-300 bg-slate-100 dark:bg-slate-700/60 px-1.5 py-0.5 rounded shrink-0" title="БИН / ИИН">
              {{ company.bin }}
            </span>
          </div>
        </div>

        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg">
          <div class="text-xs text-slate-500 dark:text-slate-400 font-medium">Тип бизнеса / Кабинет:</div>
          <div class="mt-0.5 text-slate-800 dark:text-slate-100">
            <span class="font-semibold">{{ company.business_type || '—' }}</span>
            <span class="text-slate-400 dark:text-slate-600 mx-1.5">•</span>
            <span class="font-medium text-slate-700 dark:text-slate-300">{{ company.cabinet_name || company.company_name || '—' }}</span>
          </div>
        </div>

        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg">
          <div class="text-xs text-slate-500 dark:text-slate-400 font-medium">Департамент:</div>
          <div class="mt-0.5 text-slate-800 dark:text-slate-100 flex items-center gap-1.5">
            <i class="pi pi-compass text-blue-500 text-xs"></i>
            <span class="font-semibold">{{ company.department || 'Запад' }}</span>
          </div>
        </div>

        <!-- iikoWeb Address Block -->
        <div
          v-if="company.software_type !== 'ROSTA' || company.iiko_web_address"
          class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg col-span-1 md:col-span-2 flex items-center justify-between gap-3"
        >
          <div class="flex-1 min-w-0">
            <div class="text-xs text-slate-500 dark:text-slate-400 font-medium flex items-center gap-1.5">
              <i class="pi pi-globe text-xs text-blue-500 dark:text-blue-400"></i>
              <span>Адрес iikoWeb:</span>
            </div>
            <div class="mt-0.5 flex items-center gap-2 flex-wrap">
              <template v-if="company.iiko_web_address">
                <QuickCopyBtn :text="company.iiko_web_address" label="Адрес iikoWeb" class="max-w-md sm:max-w-xl">
                  <span class="truncate block max-w-xs sm:max-w-md text-xs font-mono">{{ company.iiko_web_address }}</span>
                </QuickCopyBtn>
                <a
                  :href="company.iiko_web_address.startsWith('http') ? company.iiko_web_address : `https://${company.iiko_web_address}`"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-flex items-center gap-1 text-xs text-blue-600 dark:text-blue-400 hover:underline shrink-0 ml-1"
                  title="Открыть в браузере"
                >
                  <i class="pi pi-external-link text-[10px]"></i>
                  <span>Перейти</span>
                </a>
              </template>
              <span v-else class="text-slate-400 dark:text-slate-500 text-xs italic">
                Не указан
              </span>
            </div>
          </div>
          <Button
            v-if="company.iiko_web_address"
            icon="pi pi-external-link"
            label="Открыть"
            size="small"
            severity="secondary"
            outlined
            class="!text-xs shrink-0"
            @click="openIikoWeb"
          />
        </div>

        <!-- Connected Services Block (shown only if company has services) -->
        <div
          v-if="companyServicesList.length > 0 || company.helpdesk_its === 'Да'"
          class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg flex items-center justify-between col-span-1 md:col-span-2"
        >
          <div class="flex-1 min-w-0 pr-3">
            <div class="text-xs text-slate-500 dark:text-slate-400 font-medium flex items-center gap-1.5">
              <i class="pi pi-box text-xs text-indigo-600 dark:text-indigo-400"></i>
              Доп. услуги:
            </div>
            <div class="mt-1 flex items-center gap-1.5 flex-wrap">
              <template v-if="companyServicesList.length > 0">
                <span
                  v-for="srv in companyServicesList"
                  :key="srv.id"
                  class="inline-flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-md border"
                  :class="srv.is_its || srv.service_code === 'ITS'
                    ? getExpirationBadgeClass(srv.days_remaining)
                    : (srv.service_code === 'NOIP' ? 'bg-blue-100 text-blue-900 border-blue-300 dark:bg-blue-950/80 dark:text-blue-300 dark:border-blue-800' : 'bg-slate-100 text-slate-800 border-slate-300 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700')"
                >
                  <i :class="['text-[10px]', getServiceIcon(srv)]"></i>
                  <span>{{ srv.service_name || 'Услуга' }}</span>
                  <span v-if="srv.expires_at" class="text-[10px] font-mono opacity-80">
                    (до {{ formatDate(srv.expires_at) }})
                  </span>
                </span>
              </template>
              <template v-else-if="company.helpdesk_its === 'Да'">
                <span
                  class="inline-flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-md border"
                  :class="getExpirationBadgeClass(company.its_days_remaining ?? getDaysRemaining(company.its_expires_at))"
                >
                  <i class="pi pi-shield text-[10px] text-emerald-700"></i>
                  <span>ИТС</span>
                  <span v-if="company.its_expires_at" class="text-[10px] font-mono opacity-80">
                    (до {{ formatDate(company.its_expires_at) }})
                  </span>
                </span>
              </template>
              <span v-else class="text-xs text-slate-400 dark:text-slate-500 italic">
                Нет подключенных услуг
              </span>
            </div>
          </div>
          <Button
            label="Подробнее"
            icon="pi pi-info-circle"
            size="small"
            severity="secondary"
            outlined
            class="!text-xs shrink-0"
            @click="showServicesModal = true"
          />
        </div>

        <!-- Launch Date & Audit Block -->
        <div class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg col-span-1 md:col-span-2">
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <div class="text-xs text-slate-500 dark:text-slate-400 font-medium flex items-center gap-1">
                <i class="pi pi-calendar text-blue-600 dark:text-blue-400"></i>
                Дата запуска заведения:
              </div>
              <div class="mt-0.5 text-xs font-semibold text-slate-800 dark:text-slate-200 font-mono">
                {{ formatDateTime(company.created_at) }}
              </div>
            </div>
            <div>
              <div class="text-xs text-slate-500 dark:text-slate-400 font-medium flex items-center gap-1">
                <i class="pi pi-history text-indigo-600 dark:text-indigo-400"></i>
                Дата последнего обновления:
              </div>
              <div class="mt-0.5 text-xs font-semibold text-slate-800 dark:text-slate-200 font-mono">
                {{ formatDateTime(company.updated_at) }}
              </div>
            </div>
            <div>
              <div class="text-xs text-slate-500 dark:text-slate-400 font-medium flex items-center gap-1">
                <i class="pi pi-user text-slate-500 dark:text-slate-400"></i>
                Автор обновления:
              </div>
              <div class="mt-0.5 text-xs font-semibold text-slate-800 dark:text-slate-200">
                {{ company.updated_by_name || 'Не указан' }}
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Edit Mode: Form Inputs -->
      <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
        <!-- Launch & Update Audit Banner in Edit Mode -->
        <div v-if="company?.id && !isCopyMode" class="col-span-1 md:col-span-2 p-3 bg-blue-50/70 border border-blue-200 rounded-xl">
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs text-blue-900">
            <div>
              <div class="font-bold flex items-center gap-1 text-[11px] uppercase tracking-wider text-blue-950">
                <i class="pi pi-calendar text-blue-600"></i> Дата запуска
              </div>
              <div class="mt-0.5 font-mono font-medium">{{ formatDateTime(company.created_at) }}</div>
            </div>
            <div>
              <div class="font-bold flex items-center gap-1 text-[11px] uppercase tracking-wider text-blue-950">
                <i class="pi pi-history text-indigo-600"></i> Последнее обновление
              </div>
              <div class="mt-0.5 font-mono font-medium">{{ formatDateTime(company.updated_at) }}</div>
            </div>
            <div>
              <div class="font-bold flex items-center gap-1 text-[11px] uppercase tracking-wider text-blue-950">
                <i class="pi pi-user text-slate-600"></i> Автор обновления
              </div>
              <div class="mt-0.5 font-medium">{{ company.updated_by_name || 'Не указан' }}</div>
            </div>
          </div>
        </div>

        <!-- Copy Mode Banner -->
        <div v-else-if="isCopyMode" class="col-span-1 md:col-span-2 p-3 bg-amber-50/70 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900/50 rounded-xl text-amber-900 dark:text-amber-200 text-xs flex items-center gap-2.5">
          <i class="pi pi-copy text-amber-600 dark:text-amber-400 text-base shrink-0"></i>
          <div>
            <span class="font-bold">Создание копии заведения:</span> скопированы основные параметры (система, сеть, тип, логин/пароль, город, юр. лицо). Поля сервера, UID, CRM ID и кабинета очищены. Новая запись попадёт в базу только после нажатия «Создать запись».
          </div>
        </div>
        <!-- Software System Selector: iiko vs Rosta -->
        <div>
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Система автоматизации *</label>
          <Select
            v-model="editForm.software_type"
            :options="softwareOptions"
            optionLabel="label"
            optionValue="value"
            class="w-full text-xs"
          />
        </div>

        <!-- Node Type: Chain vs RMS -->
        <div>
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Тип узла *</label>
          <Select
            v-model="editForm.node_type"
            :options="nodeTypeOptions"
            optionLabel="label"
            optionValue="value"
            class="w-full text-xs"
          />
        </div>

        <!-- Parent Chain selector (RMS) + Technical Access Button -->
        <div
          v-if="editForm.node_type === 'RMS' || editForm.software_type !== 'ROSTA'"
          class="col-span-1 md:col-span-2 flex flex-col sm:flex-row items-stretch gap-3"
        >
          <div
            v-if="editForm.node_type === 'RMS'"
            class="flex-1 min-w-0 p-3 bg-blue-50/60 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900 rounded-xl"
          >
            <label class="block text-xs font-bold text-blue-900 dark:text-blue-300 uppercase mb-1">
              Привязать к сети (Chain)
            </label>
            <Select
              v-model="editForm.parent_chain"
              :options="chainsList"
              optionLabel="place_name"
              optionValue="id"
              placeholder="Выберите головную организацию (или оставьте пустым для одиночного заведения)"
              showClear
              filter
              class="w-full text-xs"
            >
              <template #option="{ option }">
                <div class="flex justify-between items-center w-full">
                  <span class="font-semibold">{{ option.place_name }}</span>
                  <span class="text-xs text-slate-400 font-mono">{{ option.city || '' }} ({{ option.branches_count || 0 }} филиалов)</span>
                </div>
              </template>
            </Select>
          </div>

          <div
            v-if="editForm.software_type !== 'ROSTA'"
            class="flex items-center p-3 bg-amber-50/50 dark:bg-amber-950/30 border border-amber-200/80 dark:border-amber-900/60 rounded-xl shrink-0"
            :class="editForm.node_type !== 'RMS' ? 'w-full justify-between gap-3' : 'justify-center'"
          >
            <span v-if="editForm.node_type !== 'RMS'" class="text-xs font-medium text-amber-900 dark:text-amber-200">
              Подключение через временный доступ Partners Portal
            </span>
            <Button
              type="button"
              label="Технический доступ"
              icon="pi pi-key"
              severity="warn"
              outlined
              size="small"
              class="whitespace-nowrap"
              title="Открыть окно технического доступа (требуется заполненный адрес сервера)"
              @click="handleOpenFormTechAccess"
            />
          </div>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Название заведения *</label>
          <InputText v-model="editForm.place_name" class="w-full" />
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase mb-1">Юр. лицо</label>
            <InputText v-model="editForm.company_name" class="w-full text-sm" placeholder="ИП / ТОО..." />
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase mb-1">БИН / ИИН</label>
            <InputText v-model="editForm.bin" class="w-full text-sm font-mono" placeholder="12 цифр..." maxlength="20" />
          </div>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Название кабинета</label>
          <InputText v-model="editForm.cabinet_name" class="w-full text-sm" placeholder="Кабинет в iiko..." />
        </div>

        <!-- City Dropdown with Manage Cities Modal Trigger -->
        <div>
          <div class="flex justify-between items-center mb-1">
            <label class="block text-xs font-semibold text-slate-600 uppercase">Город</label>
            <Button
              label="Управление городами"
              icon="pi pi-cog"
              text
              size="small"
              class="!p-0 !text-xs text-blue-600"
              @click="showCityModal = true"
            />
          </div>
          <Select
            v-model="editForm.city"
            :options="citiesList"
            placeholder="Выберите город"
            editable
            filter
            class="w-full text-xs"
          />
        </div>

        <!-- Business Type Dropdown with Manage Modal Trigger -->
        <div>
          <div class="flex justify-between items-center mb-1">
            <label class="block text-xs font-semibold text-slate-600 uppercase">Тип заведения</label>
            <Button
              label="Управление типами"
              icon="pi pi-cog"
              text
              size="small"
              class="!p-0 !text-xs text-blue-600"
              @click="showBusinessTypeModal = true"
            />
          </div>
          <Select
            v-model="editForm.business_type"
            :options="businessTypesList"
            placeholder="Выберите тип заведения"
            editable
            filter
            class="w-full text-xs"
          />
        </div>

        <!-- Department Dropdown with Manage Modal Trigger -->
        <div>
          <div class="flex justify-between items-center mb-1">
            <label class="block text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase">Департамент</label>
            <Button
              label="Управление департаментами"
              icon="pi pi-cog"
              text
              size="small"
              class="!p-0 !text-xs text-blue-600 dark:text-blue-400"
              @click="showDepartmentModal = true"
            />
          </div>
          <Select
            v-model="editForm.department"
            :options="departmentsList"
            placeholder="Выберите департамент"
            editable
            filter
            class="w-full text-xs"
            @change="onDepartmentChange"
          />
          <div v-if="isChain && editForm.department && editForm.department !== company?.department" class="mt-1.5 flex items-center gap-2 p-2 rounded-md bg-teal-50 dark:bg-teal-950/40 border border-teal-200 dark:border-teal-800">
            <Checkbox v-model="applyDepartmentToBranches" :binary="true" inputId="apply_dept_branches" />
            <label for="apply_dept_branches" class="text-xs font-semibold text-teal-800 dark:text-teal-200 cursor-pointer flex items-center gap-1.5">
              <i class="pi pi-compass text-teal-600"></i>
              Применить департамент «{{ editForm.department }}» ко всем входящим точкам сети ({{ branchesCount }} шт.)
            </label>
          </div>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Сервер / IP</label>
          <InputText
            v-model="editForm.server_name"
            placeholder="Например: doner-king-cc.iiko.it или ссылка https://..."
            class="w-full font-mono text-sm"
            @blur="editForm.server_name = extractServerHost(editForm.server_name)"
            @paste="onServerNamePaste"
          />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Порт</label>
          <InputText v-model="editForm.port_number" class="w-full font-mono text-sm" />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Логин сисадмина</label>
          <InputText v-model="editForm.system_admin_name" class="w-full font-mono text-sm" />
        </div>

        <div>
          <div class="flex justify-between items-center mb-1">
            <label class="block text-xs font-semibold text-slate-600 uppercase">Пароль сисадмина</label>
            <Button
              label="Сгенерировать"
              icon="pi pi-key"
              text
              size="small"
              class="!p-0 !text-xs text-blue-600"
              @click="showPassGen = true"
            />
          </div>
          <InputText v-model="editForm.system_admin_password" class="w-full font-mono text-sm" />
        </div>

        <div
          v-if="isChain && isAdminCredsChanged"
          class="col-span-1 md:col-span-2 flex items-center gap-2 p-2 rounded-md bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800"
        >
          <Checkbox
            v-model="applyAdminCredsToBranches"
            :binary="true"
            inputId="apply_admin_creds_branches"
            @change="adminCredsPromptAnswered = true"
          />
          <label
            for="apply_admin_creds_branches"
            class="text-xs font-semibold text-amber-800 dark:text-amber-200 cursor-pointer flex items-center gap-1.5"
          >
            <i class="pi pi-key text-amber-600 dark:text-amber-400"></i>
            Применить {{ adminCredsChangeBannerLabel }} администратора ко всем входящим RMS-точкам сети ({{ branchesCount }} шт.)
          </label>
        </div>

        <div v-if="editForm.software_type !== 'ROSTA'">
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">CRM ID</label>
          <InputText v-model="editForm.crm_id" class="w-full font-mono text-sm" />
        </div>

        <div v-if="editForm.software_type !== 'ROSTA'">
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">UID</label>
          <InputText v-model="editForm.uid" class="w-full font-mono text-sm" />
        </div>

        <div v-if="editForm.software_type !== 'ROSTA'">
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Partners Portal ID</label>
          <InputText
            v-model="editForm.pp_id"
            placeholder="Например: 8599526 или ссылка с clientId"
            class="w-full font-mono text-sm"
            @blur="editForm.pp_id = extractPartnersPortalId(editForm.pp_id)"
          />
        </div>

        <!-- Licence Type Dropdown with Manage Modal Trigger -->
        <div v-if="editForm.software_type !== 'ROSTA'">
          <div class="flex justify-between items-center mb-1">
            <label class="block text-xs font-semibold text-slate-600 uppercase">Тип лицензии</label>
            <Button
              label="Управление лицензиями"
              icon="pi pi-cog"
              text
              size="small"
              class="!p-0 !text-xs text-blue-600"
              @click="showLicenceTypeModal = true"
            />
          </div>
          <Select
            v-model="editForm.licence_type"
            :options="licenceTypesList"
            placeholder="Выберите тип лицензии"
            editable
            filter
            class="w-full text-xs"
          />
        </div>

        <!-- iiko Version Dropdown with link to Distributions -->
        <div v-if="editForm.software_type !== 'ROSTA'">
          <div class="flex justify-between items-center mb-1">
            <label class="block text-xs font-semibold text-slate-600 uppercase">Версия iiko</label>
            <router-link to="/distributions" class="text-[11px] text-blue-600 hover:underline flex items-center gap-1" target="_blank">
              <i class="pi pi-external-link text-[10px]"></i> Дистрибутивы
            </router-link>
          </div>
          <Select
            v-model="editForm.iiko_version"
            :options="iikoVersionsList"
            placeholder="Выберите версию iiko"
            editable
            filter
            class="w-full text-xs font-mono"
          />
        </div>

        <div class="col-span-1 md:col-span-2" v-if="editForm.software_type !== 'ROSTA'">
          <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Адрес iikoWeb</label>
          <InputText v-model="editForm.iiko_web_address" placeholder="https://..." class="w-full text-sm" />
        </div>

        <!-- Status Checkbox & Launch Date -->
        <div class="col-span-1 md:col-span-2 flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100 dark:border-slate-800">
          <div class="flex items-center gap-2">
            <Checkbox v-model="editForm.status" :binary="true" inputId="status_cb" @change="onStatusChange" />
            <label for="status_cb" class="text-sm font-semibold text-slate-800 dark:text-slate-200 cursor-pointer">
              Активное заведение (статус: <span :class="editForm.status ? 'text-emerald-600 dark:text-emerald-400 font-bold' : 'text-rose-600 dark:text-rose-400 font-bold'">{{ editForm.status ? 'Активный' : 'Неактивный' }}</span>)
            </label>
          </div>
          <div class="flex items-center gap-2">
            <label for="launch_date_input" class="text-xs font-semibold text-slate-600 dark:text-slate-300 flex items-center gap-1 whitespace-nowrap">
              <i class="pi pi-calendar text-blue-600 dark:text-blue-400 text-[11px]"></i>
              Дата запуска:
            </label>
            <input
              id="launch_date_input"
              type="date"
              v-model="editForm.launch_date"
              class="px-2 py-1 text-xs border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-900 text-slate-900 dark:text-white font-mono focus:outline-hidden focus:ring-1 focus:ring-blue-500"
            />
          </div>
        </div>

        <!-- Deactivation Details (appears when status is unchecked/inactive) -->
        <div
          v-if="!editForm.status"
          class="col-span-1 md:col-span-2 flex flex-col gap-2.5 p-3 rounded-lg border border-rose-300 dark:border-rose-800 bg-rose-50/70 dark:bg-rose-950/30 transition-all"
        >
          <div class="flex items-center justify-between gap-2 flex-wrap">
            <span class="text-xs font-bold text-rose-700 dark:text-rose-300 flex items-center gap-1.5 uppercase">
              <i class="pi pi-exclamation-circle text-rose-600 text-sm"></i>
              Деактивация заведения
            </span>
            <div class="flex items-center gap-2">
              <label class="text-xs font-semibold text-slate-700 dark:text-slate-300">Дата деактивации:</label>
              <input
                type="date"
                v-model="editForm.deactivation_date"
                class="px-2 py-1 text-xs border border-rose-300 dark:border-rose-700 rounded-md bg-white dark:bg-slate-900 text-slate-900 dark:text-white font-mono focus:outline-hidden focus:ring-1 focus:ring-rose-500"
              />
            </div>
          </div>

          <!-- If this is a CHAIN, option to cascade deactivation to all branch points -->
          <div v-if="isChain" class="flex items-center gap-2 p-2 bg-rose-100/70 dark:bg-rose-900/40 rounded-md border border-rose-300 dark:border-rose-800">
            <Checkbox v-model="applyDeactivationToBranches" :binary="true" inputId="apply_deact_branches" />
            <label for="apply_deact_branches" class="text-xs font-bold text-rose-800 dark:text-rose-200 cursor-pointer flex items-center gap-1.5">
              <i class="pi pi-exclamation-triangle text-rose-600"></i>
              Деактивировать чейн вместе со всеми точками ({{ branchesCount }} шт.)
            </label>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Комментарий / причина деактивации:
            </label>
            <textarea
              v-model="editForm.deactivation_comment"
              rows="2"
              placeholder="Укажите причину деактивации заведения (закрытие, переход на другую систему, расторжение договора и т.д.)..."
              class="w-full text-xs p-2 border border-rose-300 dark:border-rose-700 rounded-md bg-white dark:bg-slate-900 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-hidden focus:ring-1 focus:ring-rose-500"
            ></textarea>
          </div>
        </div>

        <!-- ITS Checkbox and Expiration Date -->
        <div class="col-span-1 md:col-span-2 flex flex-col gap-2 pt-1 border-t border-slate-100">
          <div class="flex items-center gap-2">
            <Checkbox v-model="editForm.is_its" :binary="true" inputId="its_cb" />
            <label for="its_cb" class="text-sm font-semibold text-slate-800 cursor-pointer flex items-center gap-1.5">
              <i class="pi pi-shield text-emerald-600 text-xs"></i>
              ИТС (<span :class="editForm.is_its ? 'text-emerald-700 font-bold' : 'text-slate-400'">{{ editForm.is_its ? 'Подключено' : 'Нет' }}</span>)
            </label>
          </div>
          <div v-if="editForm.is_its" class="flex items-center gap-3 pl-6">
            <label class="text-xs text-slate-600 dark:text-slate-400 font-semibold uppercase">Срок действия ИТС:</label>
            <input
              type="date"
              v-model="editForm.its_expires_at"
              class="px-2.5 py-1 text-xs border border-slate-300 dark:border-slate-700 dark:bg-slate-900 dark:text-white rounded-md font-mono"
            />
            <button
              type="button"
              class="text-[11px] text-blue-600 dark:text-blue-400 hover:underline cursor-pointer"
              @click="editForm.its_expires_at = '2026-12-31'"
            >
              31.12.2026
            </button>
          </div>
        </div>
      </div>

      <!-- AnyDesk Stations Section -->
      <div v-if="company?.id && !isEditing" class="pt-4 border-t border-slate-200 dark:border-slate-700">
        <div class="flex justify-between items-center mb-3">
          <div class="flex items-center gap-2">
            <i class="pi pi-desktop text-blue-600 dark:text-blue-400"></i>
            <h3 class="text-sm font-bold uppercase tracking-wider text-slate-700 dark:text-slate-200">
              Рабочие места AnyDesk ({{ company.anydesk_stations?.length || 0 }})
            </h3>
          </div>
          <Button
            v-if="authStore.canEdit"
            label="Добавить AnyDesk"
            icon="pi pi-plus"
            size="small"
            severity="primary"
            outlined
            @click="openAddStation"
          />
        </div>

        <div v-if="!company.anydesk_stations?.length" class="text-center py-6 bg-slate-50 dark:bg-slate-800/50 rounded-lg text-slate-400 dark:text-slate-500 text-sm">
          К этому заведению еще не привязано ни одного подключения AnyDesk.
        </div>

        <div v-else class="flex flex-col gap-2">
          <div
            v-for="st in company.anydesk_stations"
            :key="st.id"
            class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg flex items-center justify-between hover:border-blue-300 dark:hover:border-blue-600 transition"
          >
            <div class="flex flex-col">
              <span class="font-semibold text-slate-800 text-sm">{{ st.description || 'Рабочее место' }}</span>
              <div class="flex items-center gap-2 text-xs mt-0.5">
                <span class="text-slate-400">ID:</span>
                <QuickCopyBtn :text="st.anydesk_id" label="AnyDesk ID" />
                <span v-if="st.any_pass" class="text-slate-400 ml-2">Пароль:</span>
                <QuickCopyBtn v-if="st.any_pass" :text="st.any_pass" label="Пароль AnyDesk" />
              </div>
            </div>

            <div class="flex items-center gap-1">
              <Button
                icon="pi pi-external-link"
                label="Запустить"
                size="small"
                severity="success"
                text
                @click="openVersionSelect(st)"
                title="Выбрать профиль и запустить AnyDesk"
              />
              <Button
                icon="pi pi-chevron-down"
                size="small"
                severity="secondary"
                text
                rounded
                @click="openVersionSelect(st)"
                title="Выбрать профиль и запустить AnyDesk"
              />
              <Button
                v-if="authStore.canEdit"
                icon="pi pi-pencil"
                size="small"
                text
                severity="secondary"
                @click="openEditStation(st)"
                title="Редактировать"
              />
              <Button
                v-if="authStore.canEdit"
                icon="pi pi-trash"
                size="small"
                text
                severity="danger"
                @click="deleteStation(st)"
                title="Удалить"
              />
            </div>
          </div>
        </div>
      </div>

      <!-- WebKassa Cash Registers Section -->
      <div v-if="company?.id && !isEditing" class="pt-4 border-t border-slate-200 dark:border-slate-700">
        <div class="flex justify-between items-center mb-3 gap-2 flex-wrap">
          <div class="flex items-center gap-2">
            <i class="pi pi-globe text-sky-500 dark:text-sky-400"></i>
            <h3 class="text-sm font-bold uppercase tracking-wider text-slate-700 dark:text-slate-200">
              Кассы WebKassa ({{ companyRegisters.length }})
            </h3>
          </div>
          <div class="flex items-center gap-3">
            <Button
              v-if="authStore.canEdit"
              label="Добавить кассу"
              icon="pi pi-plus"
              size="small"
              text
              severity="primary"
              class="!py-0.5 !px-2 !text-xs font-semibold"
              @click="openCreateRegister"
            />
            <router-link
              to="/webkassa"
              class="text-xs text-blue-600 dark:text-blue-400 hover:underline font-semibold flex items-center gap-1"
            >
              <span>В реестр WebKassa</span>
              <i class="pi pi-arrow-right text-[10px]"></i>
            </router-link>
          </div>
        </div>

        <div v-if="!companyRegisters.length" class="text-center py-5 bg-slate-50 dark:bg-slate-800/50 rounded-lg text-slate-400 dark:text-slate-500 text-xs">
          К этому заведению еще не привязано ни одной кассы WebKassa.
        </div>

        <div v-else class="flex flex-col gap-2">
          <div
            v-for="reg in companyRegisters"
            :key="reg.id"
            class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-lg flex items-center justify-between hover:border-amber-300 dark:hover:border-amber-600 transition"
          >
            <div class="flex flex-col min-w-0">
              <div class="flex items-center gap-2">
                <span class="font-bold text-slate-800 dark:text-slate-100 text-sm truncate">{{ reg.name }}</span>
                <Tag
                  :value="reg.status || '—'"
                  :severity="reg.status === 'Готова к работе' ? 'success' : 'danger'"
                  class="!text-[9px] !px-1.5 font-bold"
                />
                <Tag
                  v-if="reg.is_active === false"
                  value="Не активна"
                  severity="secondary"
                  class="!text-[9px] !px-1.5 font-bold"
                />
              </div>
              <div class="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400 mt-1 flex-wrap">
                <span class="font-mono font-bold text-blue-600 dark:text-blue-400">{{ reg.serial_number }}</span>
                <span v-if="reg.login" class="inline-flex items-center gap-1">
                  • <span class="text-slate-500 dark:text-slate-400">Логин:</span>
                  <QuickCopyBtn
                    :text="reg.login"
                    label="Логин WebKassa"
                    class="inline-flex items-center"
                  >
                    <span class="font-mono font-semibold text-slate-800 dark:text-slate-100">{{ reg.login }}</span>
                  </QuickCopyBtn>
                </span>
                <span v-if="reg.organization || reg.bin_iin">
                  • <span v-if="reg.organization" class="font-medium text-slate-700 dark:text-slate-300">{{ reg.organization }}</span>
                  <span v-if="reg.organization && reg.bin_iin"> / </span>
                  <span v-if="reg.bin_iin" class="font-mono text-slate-500 dark:text-slate-400">БИН: {{ reg.bin_iin }}</span>
                </span>
                <span v-if="reg.ofd">• ОФД: {{ reg.ofd }}</span>
              </div>
            </div>

            <div class="flex items-center gap-2 shrink-0">
              <div class="text-right">
                <div class="font-bold text-xs" :class="getExpirationClass(reg.days_remaining)">
                  {{ formatDate(reg.expires_at) }}
                </div>
                <div class="text-[10px] font-mono" :class="getExpirationClass(reg.days_remaining)">
                  {{ formatDaysRemaining(reg.days_remaining) }}
                </div>
              </div>
              <Button
                icon="pi pi-pencil"
                size="small"
                text
                severity="secondary"
                title="Редактировать кассу"
                @click="openEditRegister(reg)"
              />
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Modals -->
    <AnydeskStationModal
      v-model="showStationModal"
      :company-id="company?.id"
      :station="selectedStation"
      @saved="refreshCompany"
    />
    <PasswordGeneratorModal
      v-model="showPassGen"
      :can-select="true"
      @selected="(p) => editForm.system_admin_password = p"
    />
    <CityManagementModal
      v-model="showCityModal"
      @updated="loadCities"
    />
    <BusinessTypeManagementModal
      v-model="showBusinessTypeModal"
      @updated="loadBusinessTypes"
    />
    <LicenceTypeManagementModal
      v-model="showLicenceTypeModal"
      @updated="onLicenceTypesUpdated"
    />
    <DepartmentManagementModal
      v-model="showDepartmentModal"
      @updated="loadDepartments"
    />
    <!-- AnyDesk Version Select Modal -->
    <AnydeskVersionSelectModal
      v-model="showVersionSelectModal"
      :station="selectedStationForLaunch"
    />

    <!-- Webkassa Register Modal -->
    <WebkassaRegisterModal
      v-model:visible="showWebkassaRegisterModal"
      :register="selectedWebkassaRegister"
      :default-company="company"
      @saved="onWebkassaRegisterSaved"
    />

    <!-- Modal for Detailed Connected Services -->
    <Dialog
      v-model:visible="showServicesModal"
      modal
      :header="`Подключенные услуги: ${company?.place_name || ''}`"
      :style="{ width: '720px', maxWidth: '95vw' }"
      :dismissableMask="true"
    >
      <div class="flex flex-col gap-4 py-1">
        <div v-if="companyServicesList.length > 0" class="flex flex-col gap-2.5">
          <div
            v-for="srv in companyServicesList"
            :key="srv.id"
            class="p-3 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-xl hover:border-slate-300 dark:hover:border-slate-600 transition flex flex-col gap-2 shadow-2xs"
          >
            <div class="flex items-center justify-between gap-2 flex-wrap">
              <div class="flex items-center gap-2">
                <span
                  class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0"
                  :class="srv.is_its || srv.service_code === 'ITS' ? 'bg-emerald-100 dark:bg-emerald-950/80 text-emerald-800 dark:text-emerald-300' : (srv.service_code === 'NOIP' ? 'bg-blue-100 dark:bg-blue-950/80 text-blue-800 dark:text-blue-300' : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300')"
                >
                  <i :class="['text-xs', getServiceIcon(srv)]"></i>
                </span>
                <div>
                  <div class="font-bold text-slate-900 dark:text-white text-sm">
                    {{ srv.service_name || 'Услуга' }}
                  </div>
                  <div class="text-[11px] text-slate-500 dark:text-slate-400">
                    {{ getPeriodLabel(srv.period_type) }} • {{ srv.pricing_type === 'PER_RMS' ? `По точкам RMS (${srv.quantity || 1} шт.)` : (srv.pricing_type === 'PER_FRONT' ? `По кассам Front (${srv.quantity || 1} шт.)` : 'Фиксированный тариф') }}
                  </div>
                </div>
              </div>

              <div class="flex items-center gap-2">
                <Tag
                  :value="srv.status ? 'Активна' : 'Приостановлена'"
                  :severity="srv.status ? 'success' : 'secondary'"
                  class="!text-[10px]"
                />
              </div>
            </div>

            <div class="grid grid-cols-2 sm:grid-cols-3 gap-2 pt-2 border-t border-slate-100 dark:border-slate-700 text-xs">
              <div>
                <span class="text-slate-400 dark:text-slate-500 block text-[10px] uppercase font-semibold">Срок действия:</span>
                <span
                  class="inline-flex items-center gap-1 font-mono font-medium px-2 py-0.5 rounded border mt-0.5 text-xs"
                  :class="getExpirationBadgeClass(srv.days_remaining)"
                >
                  {{ formatDate(srv.expires_at) }}
                  <span class="text-[10px] font-sans font-bold">({{ formatDaysRemaining(srv.days_remaining) }})</span>
                </span>
              </div>

              <div v-if="authStore.canEdit">
                <span class="text-slate-400 dark:text-slate-500 block text-[10px] uppercase font-semibold">Стоимость:</span>
                <span class="font-mono font-bold text-slate-900 dark:text-white block mt-0.5">
                  {{ formatCurrency(srv.total_cost) }}
                </span>
              </div>

              <div v-if="srv.comment" class="col-span-2 sm:col-span-1">
                <span class="text-slate-400 dark:text-slate-500 block text-[10px] uppercase font-semibold">Примечание:</span>
                <span class="text-slate-600 dark:text-slate-300 truncate block mt-0.5" :title="srv.comment">{{ srv.comment }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Fallback if only helpdesk_its is on company without company_services record -->
        <div v-else-if="company?.helpdesk_its === 'Да'" class="p-4 bg-emerald-50/70 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-xl flex items-center justify-between">
          <div class="flex items-center gap-3">
            <div class="w-8 h-8 rounded-lg bg-emerald-100 dark:bg-emerald-950/80 text-emerald-800 dark:text-emerald-300 flex items-center justify-center shrink-0">
              <i class="pi pi-shield text-sm"></i>
            </div>
            <div>
              <div class="font-bold text-emerald-950 dark:text-emerald-200 text-sm">ИТС (Базовое сопровождение)</div>
              <div class="text-xs text-emerald-800 dark:text-emerald-300 mt-0.5">
                Срок действия: до <span class="font-mono font-bold">{{ formatDate(company.its_expires_at) }}</span>
                <span v-if="company.its_days_remaining !== null" class="ml-1 font-semibold">({{ formatDaysRemaining(company.its_days_remaining) }})</span>
              </div>
            </div>
          </div>
          <Tag value="Активна" severity="success" class="!text-[10px]" />
        </div>

        <div v-else class="text-center py-8 text-slate-400 dark:text-slate-500 flex flex-col items-center gap-2">
          <i class="pi pi-box text-3xl text-slate-300 dark:text-slate-600"></i>
          <span>К данному заведению пока не подключено дополнительных услуг.</span>
        </div>
      </div>

      <template #footer>
        <div class="flex items-center justify-between w-full pt-2 border-t border-slate-100 dark:border-slate-800">
          <button
            type="button"
            class="inline-flex items-center gap-1.5 text-xs text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 hover:underline font-semibold cursor-pointer"
            @click="goToServices"
          >
            <i class="pi pi-cog text-xs"></i>
            Перейти в раздел «ИТС и Доп»
          </button>
          <Button label="Закрыть" severity="secondary" size="small" @click="showServicesModal = false" />
        </div>
      </template>
    </Dialog>

    <!-- Drawer Footer: Fixed Bottom Action Bar during Edit, Delete button for Superadmin in View Mode -->
    <template #footer v-if="isEditing || (company?.id && authStore.isSuperAdmin)">
      <div v-if="isEditing" class="flex items-center justify-between w-full py-1 gap-3">
        <div class="flex items-center gap-2 min-w-0">
          <span class="w-2 h-2 rounded-full bg-amber-500 animate-pulse shrink-0"></span>
          <span class="text-xs font-semibold text-slate-600 dark:text-slate-300 truncate">
            {{ editForm.place_name || company?.place_name || 'Создание заведения' }}
          </span>
        </div>
        <div class="flex items-center gap-2 shrink-0">
          <Button label="Отмена" severity="secondary" size="small" text @click="cancelEdit" />
          <Button
            label="Сохранить"
            icon="pi pi-check"
            size="small"
            severity="success"
            :loading="saving"
            @click="saveEdit"
          />
        </div>
      </div>
      <div v-else-if="company?.id && authStore.isSuperAdmin" class="flex items-center justify-end w-full py-1">
        <Button
          label="Удалить заведение"
          icon="pi pi-trash"
          severity="danger"
          outlined
          size="small"
          class="!text-xs font-semibold hover:!bg-red-50 dark:hover:!bg-red-950/40"
          @click="confirmDeleteCompany"
        />
      </div>
    </template>
    <!-- Company License Dialog -->
    <CompanyLicenseDialog
      v-model="licenseDialogVisible"
      :company="company"
      :updating="updatingLicense"
      :status-text="updatingStatusText"
      @refresh="handleLaunchLicense"
      @reload="handleLicenseReloadFromDb"
    />

    <!-- Technical Access Credentials Modal -->
    <TechAccessModal
      v-model="showTechAccessModal"
      :company="techAccessCompany"
      :action-type="techAccessActionType"
      @confirm="onTechAccessConfirm"
    />

    <!-- Chain Cascade Action Confirmation Dialog -->
    <Dialog
      v-model:visible="showCascadeConfirmDialog"
      modal
      :header="cascadeConfirmData.header"
      :style="{ width: '520px', maxWidth: '95vw' }"
      :closable="true"
      :dismissableMask="false"
      @hide="onCascadeHide"
    >
      <div class="flex items-start gap-3 py-2">
        <div :class="['w-10 h-10 rounded-full flex items-center justify-center shrink-0 mt-0.5', cascadeConfirmData.iconBg]">
          <i :class="['text-xl', cascadeConfirmData.icon, cascadeConfirmData.iconColor]"></i>
        </div>
        <div class="flex flex-col gap-2 text-sm text-slate-700 dark:text-slate-200 flex-1">
          <p class="font-semibold text-base text-slate-900 dark:text-slate-100 leading-snug">
            {{ cascadeConfirmData.question }}
          </p>
          <div class="text-xs text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-slate-800/80 p-2.5 rounded-lg border border-slate-200 dark:border-slate-700">
            {{ cascadeConfirmData.subtext }}
          </div>
        </div>
      </div>
      <template #footer>
        <div class="flex items-center justify-between gap-2 w-full pt-2">
          <Button
            label="Отмена"
            severity="secondary"
            text
            size="small"
            @click="onCascadeCancel"
          />
          <div class="flex items-center gap-2">
            <Button
              :label="cascadeConfirmData.rejectLabel || 'Нет, только чейн'"
              severity="secondary"
              outlined
              size="small"
              @click="onCascadeReject"
            />
            <Button
              :label="cascadeConfirmData.acceptLabel || 'Да, со всеми точками'"
              :severity="cascadeConfirmData.acceptSeverity || 'primary'"
              size="small"
              @click="onCascadeAccept"
            />
          </div>
        </div>
      </template>
    </Dialog>
  </Drawer>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import Drawer from 'primevue/drawer'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import Select from 'primevue/select'
import Checkbox from 'primevue/checkbox'
import Tag from 'primevue/tag'
import { useToast } from 'primevue/usetoast'
import { useConfirm } from 'primevue/useconfirm'
import { useAuthStore } from '../stores/auth'
import { useCompanionStore } from '../stores/companion'
import { companiesApi } from '../api/companies'
import { anydeskApi } from '../api/anydesk'
import { citiesApi } from '../api/cities'
import { departmentsApi } from '../api/departments'
import { businessTypesApi } from '../api/businessTypes'
import { licenceTypesApi } from '../api/licenceTypes'
import { distributionsApi } from '../api/distributions'
import QuickCopyBtn from './QuickCopyBtn.vue'
import AnydeskStationModal from './AnydeskStationModal.vue'
import PasswordGeneratorModal from './PasswordGeneratorModal.vue'
import CityManagementModal from './CityManagementModal.vue'
import DepartmentManagementModal from './DepartmentManagementModal.vue'
import BusinessTypeManagementModal from './BusinessTypeManagementModal.vue'
import LicenceTypeManagementModal from './LicenceTypeManagementModal.vue'
import AnydeskVersionSelectModal from './AnydeskVersionSelectModal.vue'
import CompanyLicenseDialog from './CompanyLicenseDialog.vue'
import WebkassaRegisterModal from './WebkassaRegisterModal.vue'
import TechAccessModal from './TechAccessModal.vue'
import { buildClearbatUrl, buildLicenseUrl, getPartnersPortalUrl, extractPartnersPortalId, extractServerHost } from '../utils/techAccess'
import { webkassaApi } from '../api/webkassa'
import {
  getDaysRemaining,
  getExpirationBadgeClass,
  getExpirationTextClass,
  getExpirationIcon,
  getExpirationDrawerBg,
  formatDaysRemaining,
  getStatusTooltip,
  getLicenseSeverity,
  getLicenseTooltip,
  getEffectiveLicenseInfo,
} from '../utils/expiration'

const props = defineProps({
  modelValue: Boolean,
  companyId: [Number, String],
})
const emit = defineEmits(['update:modelValue', 'updated', 'deleted', 'server-status-updated'])

const toast = useToast()
const confirm = useConfirm()
const authStore = useAuthStore()
const companionStore = useCompanionStore()
const router = useRouter()

const updatingLicense = ref(false)
const updatingStatusText = ref('')
const licenseDialogVisible = ref(false)
const keyModulesVersion = ref(0)

const onKeyModulesUpdated = () => {
  keyModulesVersion.value++
}

onMounted(() => {
  window.addEventListener('ksz_key_modules_updated', onKeyModulesUpdated)
})

onUnmounted(() => {
  window.removeEventListener('ksz_key_modules_updated', onKeyModulesUpdated)
})

const effectiveLicense = computed(() => {
  const _ = keyModulesVersion.value
  return getEffectiveLicenseInfo(company.value)
})

const licenseButtonSeverity = computed(() => {
  if (effectiveLicense.value.status === 'error') return 'danger'
  if (effectiveLicense.value.status === 'active') return 'success'
  if (effectiveLicense.value.status === 'expired') return 'warn'
  return 'secondary'
})

const licenseButtonLabel = computed(() => {
  const c = company.value
  if (c?.last_license_error) {
    return 'Лицензия (Ошибка)'
  }
  const info = effectiveLicense.value
  if (info.isPermanent) {
    return 'Лицензия (Бессрочно)'
  }
  if (info.date) {
    try {
      const parts = info.date.split('-')
      if (parts.length === 3) {
        return `Лицензия (${parts[2]}.${parts[1]})`
      }
    } catch (e) {}
  }
  return 'Лицензия'
})

const visible = ref(props.modelValue)
watch(() => props.modelValue, async (val) => {
  visible.value = val
  if (val) {
    isCopyMode.value = false
    applyDeactivationToBranches.value = false
    applyDepartmentToBranches.value = false
    applyAdminCredsToBranches.value = false
    deactivationPromptAnswered.value = false
    departmentPromptAnswered.value = false
    adminCredsPromptAnswered.value = false
    if (props.companyId) {
      await loadCompany(props.companyId)
    } else {
      // Creation mode for new company
      await loadAllOptions()
      company.value = {
        place_name: '',
        company_name: '',
        bin: '',
        cabinet_name: '',
        status: true,
        is_its: false,
        software_type: 'IIKO',
        node_type: 'RMS',
        parent_chain: null,
      }
      editForm.value = {
        place_name: '',
        company_name: '',
        bin: '',
        cabinet_name: '',
        city: '',
        department: 'Запад',
        business_type: '',
        server_name: '',
        port_number: '443',
        system_admin_name: 'iikoadm',
        system_admin_password: '',
        crm_id: '',
        uid: '',
        pp_id: '',
        licence_type: '',
        iiko_version: '',
        iiko_web_address: '',
        status: true,
        launch_date: new Date().toISOString().slice(0, 10),
        deactivation_comment: '',
        deactivation_date: null,
        is_its: false,
        software_type: 'IIKO',
        node_type: 'RMS',
        parent_chain: null,
      }
      isEditing.value = true
      resetServerStatus()
    }
  } else {
    isCopyMode.value = false
    isEditing.value = false
    resetServerStatus()
  }
})
watch(visible, (val) => emit('update:modelValue', val))

const loading = ref(false)
const company = ref(null)
const isEditing = ref(false)
const isCopyMode = ref(false)
const saving = ref(false)
const showPassword = ref(false)

// iiko Server availability status (shows saved DB status permanently; auto-checks only if never checked before, or on force click)
const serverStatus = ref('idle') // 'idle' | 'checking' | 'online' | 'offline'
const serverStatusInfo = ref(null)
let serverCheckSeq = 0

const resetServerStatus = () => {
  serverCheckSeq += 1
  serverStatus.value = 'idle'
  serverStatusInfo.value = null
}

const checkServerAvailability = async (comp, { force = false } = {}) => {
  const seq = ++serverCheckSeq

  const rawServer = (comp?.server_name || '').trim()
  if (!comp?.id || comp.software_type === 'ROSTA' || !rawServer) {
    serverStatus.value = 'idle'
    serverStatusInfo.value = null
    return
  }

  // Always show last saved DB status without expiring; only auto-probe if never checked before
  if (!force && comp.server_checked_at && (comp.server_status === 'online' || comp.server_status === 'offline')) {
    const checkedTs = new Date(comp.server_checked_at).getTime()
    serverStatus.value = comp.server_status
    serverStatusInfo.value = {
      reason: comp.server_status_reason || (comp.server_status === 'online' ? 'HTTP 200' : 'Сервер недоступен'),
      latency_ms: comp.server_latency_ms,
      checkedAt: Number.isNaN(checkedTs) ? null : checkedTs,
    }
    return
  }

  serverStatus.value = 'checking'
  try {
    const res = await companiesApi.checkServer(comp.id, force ? { force: 1 } : {})
    if (seq !== serverCheckSeq || !visible.value) return
    const data = res.data || {}
    if (data.status === 'unknown') {
      serverStatus.value = 'idle'
      serverStatusInfo.value = null
    } else {
      const nextStatus = data.available ? 'online' : 'offline'
      const checkedAtIso = data.checked_at || new Date().toISOString()
      const checkedAtTs = new Date(checkedAtIso).getTime()
      serverStatus.value = nextStatus
      serverStatusInfo.value = {
        reason: data.reason,
        latency_ms: data.latency_ms,
        checkedAt: Number.isNaN(checkedAtTs) ? Date.now() : checkedAtTs,
      }
      // Keep local company object & main table row synced
      if (company.value && company.value.id === comp.id) {
        company.value.server_status = nextStatus
        company.value.server_status_reason = data.reason || ''
        company.value.server_latency_ms = data.latency_ms ?? null
        company.value.server_checked_at = checkedAtIso
      }
      emit('server-status-updated', {
        id: comp.id,
        server_status: nextStatus,
        server_status_reason: data.reason || '',
        server_latency_ms: data.latency_ms ?? null,
        server_checked_at: checkedAtIso,
      })
    }
  } catch (e) {
    if (seq !== serverCheckSeq || !visible.value) return
    serverStatus.value = 'offline'
    serverStatusInfo.value = { reason: 'Не удалось выполнить проверку сервера' }
  }
}

const serverSplitContainerClass = computed(() => {
  if (serverStatus.value === 'online') {
    return 'bg-transparent border-emerald-500 dark:border-emerald-400 text-emerald-700 dark:text-emerald-300 shadow-[0_0_0_1px_rgba(16,185,129,0.35),0_0_10px_rgba(16,185,129,0.45)] dark:shadow-[0_0_0_1px_rgba(52,211,153,0.4),0_0_12px_rgba(52,211,153,0.45)]'
  }
  if (serverStatus.value === 'offline') {
    return 'bg-transparent border-rose-500 dark:border-rose-400 text-rose-700 dark:text-rose-300 shadow-[0_0_0_1px_rgba(244,63,94,0.35),0_0_10px_rgba(244,63,94,0.45)] dark:shadow-[0_0_0_1px_rgba(251,113,133,0.4),0_0_12px_rgba(251,113,133,0.45)]'
  }
  return 'bg-transparent border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-300'
})

const serverSplitMainBtnClass = computed(() => {
  if (serverStatus.value === 'online') {
    return 'hover:bg-emerald-50/70 dark:hover:bg-emerald-950/35'
  }
  if (serverStatus.value === 'offline') {
    return 'hover:bg-rose-50/70 dark:hover:bg-rose-950/35'
  }
  return 'hover:bg-slate-200/60 dark:hover:bg-slate-700/50'
})

const serverSplitRefreshBtnClass = computed(() => {
  if (serverStatus.value === 'online') {
    return 'border-emerald-500/40 dark:border-emerald-400/40 hover:bg-emerald-50/70 dark:hover:bg-emerald-950/35'
  }
  if (serverStatus.value === 'offline') {
    return 'border-rose-500/40 dark:border-rose-400/40 hover:bg-rose-50/70 dark:hover:bg-rose-950/35'
  }
  return 'border-slate-300 dark:border-slate-600 hover:bg-slate-200/60 dark:hover:bg-slate-700/50'
})

const serverButtonIcon = computed(() => {
  if (serverStatus.value === 'offline') return 'pi pi-exclamation-triangle'
  return 'pi pi-external-link'
})

const formatCheckedTime = (ts) => {
  if (!ts) return ''
  try {
    return new Date(ts).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
  } catch (e) {
    return ''
  }
}

const serverButtonTooltip = computed(() => {
  if (serverStatus.value === 'checking') {
    return 'Проверка доступности сервера...'
  }
  const checkedStr = formatCheckedTime(serverStatusInfo.value?.checkedAt)
  const checkedSuffix = checkedStr ? ` • проверено в ${checkedStr}` : ''
  if (serverStatus.value === 'online') {
    const details = []
    if (serverStatusInfo.value?.reason) details.push(serverStatusInfo.value.reason)
    if (serverStatusInfo.value?.latency_ms != null) details.push(`${serverStatusInfo.value.latency_ms} мс`)
    const suffix = details.length ? ` (${details.join(', ')})` : ''
    return `Сервер доступен${suffix}${checkedSuffix} — открыть Server и перепроверить`
  }
  if (serverStatus.value === 'offline') {
    const reason = serverStatusInfo.value?.reason || 'Нет ответа'
    return `Сервер недоступен: ${reason}${checkedSuffix} — нажмите, чтобы открыть и перепроверить`
  }
  return 'Открыть Server и скопировать пароль администратора'
})
const showPassGen = ref(false)
const showCityModal = ref(false)
const showDepartmentModal = ref(false)
const showBusinessTypeModal = ref(false)
const showLicenceTypeModal = ref(false)
const showVersionSelectModal = ref(false)
const selectedStationForLaunch = ref(null)

const showStationModal = ref(false)
const selectedStation = ref(null)

const showServicesModal = ref(false)
const companyServicesList = computed(() => company.value?.company_services || [])

const getServiceIcon = (srv) => {
  if (!srv) return 'pi pi-box'
  if (srv.is_its || srv.service_code === 'ITS') return 'pi pi-shield text-emerald-700'
  if (srv.service_code === 'NOIP') return 'pi pi-server text-blue-700'
  if (srv.service_code === 'WHATSAPP') return 'pi pi-whatsapp text-green-700'
  return 'pi pi-box text-indigo-600'
}

const getPeriodLabel = (period) => {
  switch (period) {
    case 'MONTHLY': return 'Ежемесячно'
    case 'QUARTERLY': return 'Квартально'
    case 'YEARLY': return 'Ежегодно'
    case 'ONE_TIME': return 'Разовая'
    default: return period || 'Ежемесячно'
  }
}

const goToServices = () => {
  showServicesModal.value = false
  visible.value = false
  router.push('/services')
}

const chainsList = ref([])
const citiesList = ref([])
const departmentsList = ref([])
const businessTypesList = ref([])
const licenceTypesList = ref([])
const iikoVersionsList = ref([])

const softwareOptions = [
  { label: 'iiko', value: 'IIKO' },
  { label: 'Rosta', value: 'ROSTA' },
]

const nodeTypeOptions = [
  { label: 'Chain (Сеть / ГО)', value: 'CHAIN' },
  { label: 'RMS (Точка / Филиал)', value: 'RMS' },
]

const editForm = ref({})

watch(() => editForm.value?.status, (newStatus) => {
  if (editForm.value && !newStatus && !editForm.value.deactivation_date) {
    editForm.value.deactivation_date = new Date().toISOString().slice(0, 10)
  }
})

const isChain = computed(() => {
  return (company.value?.node_type === 'CHAIN' || editForm.value?.node_type === 'CHAIN') && !isCopyMode.value && !!company.value?.id
})
const branchesCount = computed(() => company.value?.branches_count || 0)
const applyDeactivationToBranches = ref(false)
const applyDepartmentToBranches = ref(false)
const applyAdminCredsToBranches = ref(false)
const deactivationPromptAnswered = ref(false)
const departmentPromptAnswered = ref(false)
const adminCredsPromptAnswered = ref(false)

const isAdminLoginChanged = computed(() => {
  return (editForm.value.system_admin_name || '') !== (company.value?.system_admin_name || '')
})
const isAdminPasswordChanged = computed(() => {
  return (editForm.value.system_admin_password || '') !== (company.value?.system_admin_password || '')
})
const isAdminCredsChanged = computed(() => {
  return isAdminLoginChanged.value || isAdminPasswordChanged.value
})
const adminCredsChangeBannerLabel = computed(() => {
  if (isAdminLoginChanged.value && isAdminPasswordChanged.value) return 'новые логин и пароль'
  if (isAdminLoginChanged.value) return 'новый логин'
  return 'новый пароль'
})

watch(isAdminCredsChanged, (changed) => {
  if (!changed) {
    applyAdminCredsToBranches.value = false
    adminCredsPromptAnswered.value = false
  }
})

const showCascadeConfirmDialog = ref(false)
const cascadeConfirmData = ref({
  header: '',
  question: '',
  subtext: '',
  icon: 'pi pi-exclamation-triangle',
  iconColor: 'text-rose-600 dark:text-rose-400',
  iconBg: 'bg-rose-100 dark:bg-rose-950/60',
  acceptLabel: 'Да, со всеми точками',
  acceptSeverity: 'danger',
  rejectLabel: 'Нет, только чейн',
})
let cascadeResolver = null

const askCascadeConfirm = (options) => {
  return new Promise((resolve) => {
    cascadeConfirmData.value = {
      header: options.header || 'Подтверждение действия',
      question: options.question || '',
      subtext: options.subtext || '',
      icon: options.icon || 'pi pi-exclamation-triangle',
      iconColor: options.iconColor || 'text-rose-600 dark:text-rose-400',
      iconBg: options.iconBg || 'bg-rose-100 dark:bg-rose-950/60',
      acceptLabel: options.acceptLabel || 'Да, со всеми точками',
      acceptSeverity: options.acceptSeverity || 'primary',
      rejectLabel: options.rejectLabel || 'Нет, только чейн',
    }
    cascadeResolver = resolve
    showCascadeConfirmDialog.value = true
  })
}

const onCascadeAccept = () => {
  if (cascadeResolver) {
    const fn = cascadeResolver
    cascadeResolver = null
    fn(true)
  }
  showCascadeConfirmDialog.value = false
}

const onCascadeReject = () => {
  if (cascadeResolver) {
    const fn = cascadeResolver
    cascadeResolver = null
    fn(false)
  }
  showCascadeConfirmDialog.value = false
}

const onCascadeCancel = () => {
  if (cascadeResolver) {
    const fn = cascadeResolver
    cascadeResolver = null
    fn(null)
  }
  showCascadeConfirmDialog.value = false
}

const onCascadeHide = () => {
  if (cascadeResolver) {
    const fn = cascadeResolver
    cascadeResolver = null
    fn(null)
  }
}

const promptChainDeactivation = async () => {
  const count = branchesCount.value
  const res = await askCascadeConfirm({
    header: 'Подтверждение деактивации чейна',
    question: 'Вы хотите деактивировать чейн вместе со всеми точками?',
    subtext: count > 0 
      ? `В данный чейн входит ${count} заведений (точек). При выборе «Да, со всеми точками» все входящие точки будут деактивированы, а их статус ИТС сброшен.`
      : 'Все входящие в данный чейн заведения (точки) будут деактивированы, а их статус ИТС сброшен.',
    icon: 'pi pi-exclamation-triangle',
    iconColor: 'text-rose-600 dark:text-rose-400',
    iconBg: 'bg-rose-100 dark:bg-rose-950/60',
    acceptLabel: 'Да, со всеми точками',
    acceptSeverity: 'danger',
    rejectLabel: 'Нет, только чейн',
  })
  if (res === true) {
    applyDeactivationToBranches.value = true
    deactivationPromptAnswered.value = true
    return true
  } else if (res === false) {
    applyDeactivationToBranches.value = false
    deactivationPromptAnswered.value = true
    return false
  } else {
    return null
  }
}

const promptChainDepartment = async () => {
  const count = branchesCount.value
  const newDept = editForm.value.department
  const res = await askCascadeConfirm({
    header: 'Смена департамента сети',
    question: 'Вы хотите изменить департамент для чейна вместе со всеми точками?',
    subtext: count > 0 
      ? `В данный чейн входит ${count} заведений (точек). Новый департамент «${newDept}» будет установлен для чейна и для всех входящих точек.`
      : `Новый департамент «${newDept}» будет установлен для чейна и для всех входящих точек.`,
    icon: 'pi pi-compass',
    iconColor: 'text-teal-600 dark:text-teal-400',
    iconBg: 'bg-teal-100 dark:bg-teal-950/60',
    acceptLabel: 'Да, со всеми точками',
    acceptSeverity: 'primary',
    rejectLabel: 'Нет, только чейн',
  })
  if (res === true) {
    applyDepartmentToBranches.value = true
    departmentPromptAnswered.value = true
    return true
  } else if (res === false) {
    applyDepartmentToBranches.value = false
    departmentPromptAnswered.value = true
    return false
  } else {
    return null
  }
}

const promptChainAdminCreds = async () => {
  const count = branchesCount.value
  const label = adminCredsChangeBannerLabel.value
  const res = await askCascadeConfirm({
    header: 'Обновление данных администратора сети',
    question: `Вы хотите применить ${label} администратора ко всем RMS-точкам этого чейна?`,
    subtext: count > 0
      ? `В данный чейн входит ${count} активных RMS-точек. При выборе «Да, для всех RMS» ${label} администратора будут обновлены для чейна и всех входящих RMS-точек.`
      : `При выборе «Да, для всех RMS» ${label} администратора будут обновлены для чейна и всех входящих RMS-точек.`,
    icon: 'pi pi-key',
    iconColor: 'text-amber-600 dark:text-amber-400',
    iconBg: 'bg-amber-100 dark:bg-amber-950/60',
    acceptLabel: 'Да, для всех RMS',
    acceptSeverity: 'primary',
    rejectLabel: 'Нет, только чейн',
  })
  if (res === true) {
    applyAdminCredsToBranches.value = true
    adminCredsPromptAnswered.value = true
    return true
  } else if (res === false) {
    applyAdminCredsToBranches.value = false
    adminCredsPromptAnswered.value = true
    return false
  } else {
    return null
  }
}

const onStatusChange = async () => {
  if (isChain.value && !editForm.value.status) {
    const res = await promptChainDeactivation()
    if (res === null) {
      editForm.value.status = true
    }
  } else {
    applyDeactivationToBranches.value = false
    deactivationPromptAnswered.value = false
  }
}

const onDepartmentChange = async () => {
  if (isChain.value && editForm.value.department && editForm.value.department !== company.value?.department) {
    const res = await promptChainDepartment()
    if (res === null) {
      editForm.value.department = company.value?.department || 'Запад'
    }
  } else {
    applyDepartmentToBranches.value = false
    departmentPromptAnswered.value = false
  }
}

const loadCities = async () => {
  try {
    const res = await citiesApi.getCities({ page_size: 200 })
    citiesList.value = (res.data.results || res.data).map(c => c.name)
  } catch (e) {}
}

const loadChains = async () => {
  try {
    const res = await companiesApi.getChains()
    chainsList.value = res.data
  } catch (e) {}
}

const loadDepartments = async () => {
  try {
    const res = await departmentsApi.getDepartments({ page_size: 200 })
    departmentsList.value = (res.data.results || res.data).map(d => d.name)
  } catch (e) {}
}

const loadBusinessTypes = async () => {
  try {
    const res = await businessTypesApi.getBusinessTypes({ page_size: 200 })
    businessTypesList.value = (res.data.results || res.data).map(b => b.name)
  } catch (e) {}
}

const loadLicenceTypes = async () => {
  try {
    const res = await licenceTypesApi.getLicenceTypes({ page_size: 200 })
    const items = res.data.results || res.data
    licenceTypesList.value = items.map(l => l.name)
    return items
  } catch (e) {
    return []
  }
}

const onLicenceTypesUpdated = async () => {
  const items = await loadLicenceTypes()
  if (company.value?.licence_type && Array.isArray(items)) {
    const matched = items.find(
      l => l.name?.trim().toLowerCase() === company.value.licence_type.trim().toLowerCase()
    )
    if (matched) {
      company.value.requires_tech_access = !!matched.requires_tech_access
    }
  }
  emit('updated', company.value)
}

const loadIikoVersions = async () => {
  try {
    const res = await distributionsApi.getVersions()
    iikoVersionsList.value = res.data
  } catch (e) {}
}

const loadAllOptions = async () => {
  await Promise.all([
    loadCities(),
    loadDepartments(),
    loadChains(),
    loadBusinessTypes(),
    loadLicenceTypes(),
    loadIikoVersions(),
  ])
}

const companyRegisters = ref([])
const showWebkassaRegisterModal = ref(false)
const selectedWebkassaRegister = ref(null)

const loadCompanyRegisters = async (cid) => {
  if (!cid) {
    companyRegisters.value = []
    return
  }
  try {
    const res = await webkassaApi.getRegisters({ company_id: cid, page_size: 100 })
    companyRegisters.value = res.data?.results || res.data || []
  } catch (e) {
    companyRegisters.value = []
  }
}

const openCreateRegister = () => {
  selectedWebkassaRegister.value = null
  showWebkassaRegisterModal.value = true
}

const openEditRegister = (reg) => {
  selectedWebkassaRegister.value = reg
  showWebkassaRegisterModal.value = true
}

const onWebkassaRegisterSaved = async () => {
  await loadCompanyRegisters(company.value?.id)
  emit('updated')
}

const getExpirationClass = (days) => {
  if (days === null || days === undefined) return 'text-slate-400'
  if (days < 0) return 'text-rose-600 dark:text-rose-400 font-bold'
  if (days <= 3) return 'text-orange-600 dark:text-orange-400 font-bold'
  if (days <= 7) return 'text-amber-600 dark:text-amber-400 font-semibold'
  if (days <= 30) return 'text-blue-600 dark:text-blue-400'
  return 'text-emerald-600 dark:text-emerald-400'
}

const loadCompany = async (id) => {
  loading.value = true
  isEditing.value = false
  isCopyMode.value = false
  resetServerStatus()
  try {
    const res = await companiesApi.getCompany(id)
    company.value = res.data
    loadCompanyRegisters(id)
    checkServerAvailability(res.data)
  } catch (err) {
    toast.add({ severity: 'error', summary: 'Ошибка', detail: 'Не удалось загрузить данные заведения', life: 3000 })
  } finally {
    loading.value = false
  }
}

const refreshCompany = () => {
  if (company.value?.id) {
    loadCompany(company.value.id)
    emit('updated')
  }
}

const startCopy = async () => {
  await loadAllOptions()
  const orig = company.value || {}
  editForm.value = {
    // Название с добавлением (copy)
    place_name: orig.place_name ? `${orig.place_name} (copy)` : '(copy)',

    // Скопированные поля по ТЗ:
    // 1. Система автоматизации
    software_type: orig.software_type || 'IIKO',
    // 2. Привязка к сетям если оно есть
    parent_chain: orig.parent_chain || null,
    // 3. Тип узла
    node_type: orig.node_type || 'RMS',
    // 4. Логин и пароль
    system_admin_name: orig.system_admin_name || 'iikoadm',
    system_admin_password: orig.system_admin_password || '',
    // 5. Тип лицензии
    licence_type: orig.licence_type || '',
    // 6. Порт
    port_number: orig.port_number || '443',
    // 7. Город
    city: orig.city || '',
    department: orig.department || 'Запад',
    // 8. Юр лицо
    company_name: orig.company_name || '',
    bin: orig.bin || '',
    // 9. Тип заведения (бизнеса)
    business_type: orig.business_type || '',

    // Другие базовые свойства
    iiko_rosta: orig.iiko_rosta || '',
    no_ip: orig.no_ip || '',
    iiko_version: orig.iiko_version || '',
    sort_number: orig.sort_number || 0,
    status: orig.status !== undefined ? orig.status : true,
    launch_date: new Date().toISOString().slice(0, 10),
    deactivation_comment: '',
    deactivation_date: null,

    // ПОЛЯ, КОТОРЫЕ ОБЯЗАТЕЛЬНО ДОЛЖНЫ БЫТЬ ЧИСТЫМИ:
    uid: '',
    pp_id: '',
    server_name: '',
    crm_id: '',
    cabinet_name: '',
    // Для заведений внутри сети (Chain) сохраняем общий адрес iikoWeb
    iiko_web_address: orig.parent_chain ? (orig.iiko_web_address || '') : '',

    // ИТС настройки
    is_its: orig.helpdesk_its === 'Да',
    its_expires_at: orig.its_expires_at || '2026-12-31',
  }
  isCopyMode.value = true
  isEditing.value = true
}

const startEdit = async () => {
  await loadAllOptions()
  isCopyMode.value = false
  applyDeactivationToBranches.value = false
  applyDepartmentToBranches.value = false
  applyAdminCredsToBranches.value = false
  deactivationPromptAnswered.value = false
  departmentPromptAnswered.value = false
  adminCredsPromptAnswered.value = false
  editForm.value = {
    ...company.value,
    pp_id: company.value.pp_id || '',
    launch_date: company.value.launch_date || '',
    deactivation_comment: company.value.deactivation_comment || '',
    deactivation_date: company.value.deactivation_date || (company.value.status ? null : new Date().toISOString().slice(0, 10)),
    department: company.value.department || 'Запад',
    cabinet_name: company.value.cabinet_name || '',
    is_its: company.value.helpdesk_its === 'Да',
    its_expires_at: company.value.its_expires_at || '2026-12-31',
    software_type: company.value.software_type || 'IIKO',
    node_type: company.value.node_type || 'RMS',
    parent_chain: company.value.parent_chain || null,
  }
  isEditing.value = true
}

const cancelEdit = () => {
  if (isCopyMode.value) {
    isCopyMode.value = false
    isEditing.value = false
  } else if (!company.value?.id) {
    visible.value = false
  } else {
    isEditing.value = false
  }
}

const saveEdit = async () => {
  if (!editForm.value.place_name?.trim()) {
    toast.add({ severity: 'warn', summary: 'Внимание', detail: 'Укажите название заведения', life: 3000 })
    return
  }

  // If chain status changed to deactivated and prompt was not answered, prompt now
  if (isChain.value && !editForm.value.status && !deactivationPromptAnswered.value) {
    const res = await promptChainDeactivation()
    if (res === null) return
  }

  // If chain department changed and prompt was not answered, prompt now
  if (isChain.value && editForm.value.department && editForm.value.department !== company.value?.department && !departmentPromptAnswered.value) {
    const res = await promptChainDepartment()
    if (res === null) return
  }

  // If chain admin login or password changed and prompt was not answered, prompt now
  if (isChain.value && isAdminCredsChanged.value && !adminCredsPromptAnswered.value) {
    const res = await promptChainAdminCreds()
    if (res === null) return
  }

  saving.value = true
  try {
    const {
      id,
      branches_count,
      anydesk_stations,
      company_services,
      distribution_link,
      its_days_remaining,
      updated_by_name,
      created_at,
      updated_at,
      license_data,
      license_updated_at,
      last_license_error,
      its_cost,
      parent_chain_name,
      stations_count,
      is_its,
      ...cleanData
    } = editForm.value

    const payload = {
      ...cleanData,
      server_name: extractServerHost(editForm.value.server_name),
      pp_id: extractPartnersPortalId(editForm.value.pp_id),
      cabinet_name: editForm.value.cabinet_name || '',
      helpdesk_its: editForm.value.is_its ? 'Да' : 'Нет',
      its_expires_at: editForm.value.is_its ? (editForm.value.its_expires_at || '2026-12-31') : null,
      launch_date: editForm.value.launch_date || null,
      deactivation_comment: !editForm.value.status ? (editForm.value.deactivation_comment || '') : '',
      deactivation_date: !editForm.value.status ? (editForm.value.deactivation_date || new Date().toISOString().slice(0, 10)) : null,
      apply_deactivation_to_branches: isChain.value && !editForm.value.status ? applyDeactivationToBranches.value : false,
      apply_department_to_branches: isChain.value && editForm.value.department !== company.value?.department ? applyDepartmentToBranches.value : false,
      apply_admin_login_to_branches: isChain.value && isAdminLoginChanged.value ? applyAdminCredsToBranches.value : false,
      apply_admin_password_to_branches: isChain.value && isAdminPasswordChanged.value ? applyAdminCredsToBranches.value : false,
    }
    let res
    if (company.value?.id && !isCopyMode.value) {
      res = await companiesApi.updateCompany(company.value.id, payload)
      const cascadeNotes = []
      if (payload.apply_deactivation_to_branches) {
        cascadeNotes.push(`чейн и все входящие точки (${branchesCount.value} шт.) успешно деактивированы`)
      }
      if (payload.apply_department_to_branches) {
        cascadeNotes.push(`департамент «${payload.department}» применен к чейну и всем входящим точкам (${branchesCount.value} шт.)`)
      }
      if (payload.apply_admin_login_to_branches || payload.apply_admin_password_to_branches) {
        const credsLabel = payload.apply_admin_login_to_branches && payload.apply_admin_password_to_branches
          ? 'логин и пароль администратора применены'
          : payload.apply_admin_login_to_branches
            ? 'логин администратора применен'
            : 'пароль администратора применен'
        cascadeNotes.push(`${credsLabel} к чейну и всем входящим RMS-точкам (${branchesCount.value} шт.)`)
      }
      const successDetail = cascadeNotes.length
        ? cascadeNotes.map((s, idx) => idx === 0 ? s.charAt(0).toUpperCase() + s.slice(1) : s).join('; ')
        : 'Данные заведения сохранены'
      toast.add({ severity: 'success', summary: 'Успешно', detail: successDetail, life: 3000 })
    } else {
      res = await companiesApi.createCompany(payload)
      toast.add({
        severity: 'success',
        summary: 'Успешно',
        detail: isCopyMode.value ? `Копия заведения «${res.data?.place_name}» успешно создана` : 'Заведение успешно создано',
        life: 3000
      })
    }
    company.value = res.data
    isCopyMode.value = false
    isEditing.value = false
    checkServerAvailability(res.data)
    emit('updated')
  } catch (err) {
    const errorMsg = err.response?.data ? (typeof err.response.data === 'object' ? JSON.stringify(err.response.data) : err.response.data) : err.message
    toast.add({ severity: 'error', summary: 'Ошибка сохранения', detail: errorMsg, life: 4000 })
  } finally {
    saving.value = false
  }
}

// Technical Access Modal state
const showTechAccessModal = ref(false)
const techAccessActionType = ref('backoffice')
const techAccessFromForm = ref(false)

const onServerNamePaste = () => {
  setTimeout(() => {
    editForm.value.server_name = extractServerHost(editForm.value.server_name)
  }, 0)
}

const techAccessCompany = computed(() => {
  if (techAccessFromForm.value) {
    return {
      id: (!isCopyMode.value && company.value?.id) ? company.value.id : null,
      place_name: editForm.value.place_name?.trim() || company.value?.place_name || 'Новое заведение',
      licence_type: editForm.value.licence_type || '',
      node_type: editForm.value.node_type || 'RMS',
      uid: editForm.value.uid?.trim() || '',
      pp_id: extractPartnersPortalId(editForm.value.pp_id),
      server_name: extractServerHost(editForm.value.server_name),
      port_number: editForm.value.port_number?.trim() || '443',
      status: editForm.value.status,
    }
  }
  return company.value
})

const handleOpenFormTechAccess = () => {
  const serverName = extractServerHost(editForm.value.server_name)
  editForm.value.server_name = serverName
  if (!serverName) {
    toast.add({
      severity: 'warn',
      summary: 'Не указан адрес сервера',
      detail: 'Заполните поле «Сервер / IP» перед использованием технического доступа.',
      life: 3500,
    })
    return
  }
  techAccessFromForm.value = true
  techAccessActionType.value = 'manual'
  showTechAccessModal.value = true
}

const onTechAccessConfirm = async (creds) => {
  const action = creds?.action || (techAccessActionType.value === 'license' ? 'license' : 'backoffice')
  const targetOverride = techAccessFromForm.value ? techAccessCompany.value : null
  if (action === 'license') {
    await executeLaunchLicense(creds, targetOverride)
  } else {
    await executeLaunchBackoffice(creds, targetOverride)
  }
}

// Handlers for Operational Launch
const handleLaunchBackoffice = async () => {
  const c = company.value
  if (!c?.server_name) {
    toast.add({ severity: 'warn', summary: 'Внимание', detail: 'Адрес сервера не указан', life: 3000 })
    return
  }

  if (c.requires_tech_access) {
    techAccessFromForm.value = false
    techAccessActionType.value = 'backoffice'
    showTechAccessModal.value = true
    return
  }

  await executeLaunchBackoffice()
}

const executeLaunchBackoffice = async (overrideCreds = null, targetOverride = null) => {
  const c = targetOverride || company.value
  if (!c?.server_name) return

  let clearbatUrl = ''
  let login = c.system_admin_name || 'iikoadm'
  let plainPass = c.system_admin_password || ''

  if (overrideCreds) {
    login = overrideCreds.login
    plainPass = overrideCreds.password
    clearbatUrl = buildClearbatUrl({
      server: c.server_name,
      port: c.port_number || '443',
      login,
      password: plainPass,
    })
  } else {
    try {
      const p = await companiesApi.getClearbatParams(c.id)
      clearbatUrl = p.data.clearbat_url
      if (p.data && p.data.password) plainPass = p.data.password
    } catch (e) {}
  }

  if (companionStore.isOnline) {
    companionStore.launchBackoffice({
      server: c.server_name,
      port: c.port_number || '443',
      login,
      password: plainPass,
      clearbatUrl,
    })
  } else if (clearbatUrl) {
    window.location.href = clearbatUrl
  }

  toast.add({
    severity: 'info',
    summary: 'Запуск BackOffice',
    detail: overrideCreds ? 'Запрос на открытие отправлен с временным тех. доступом...' : 'Запрос на открытие отправлен...',
    life: 2500,
  })
}

const handleInsertClearbat = async () => {
  const c = company.value
  if (!c.server_name) {
    toast.add({
      severity: 'warn',
      summary: 'ClearBat',
      detail: 'Укажите адрес сервера (IP/домен) заведения перед добавлением в ClearBat',
      life: 3500,
    })
    return
  }

  let clearbatPass = ''
  try {
    const p = await companiesApi.getClearbatParams(c.id)
    if (p.data && p.data.clearbat_password) {
      clearbatPass = p.data.clearbat_password
    } else if (p.data && p.data.password) {
      clearbatPass = btoa(unescape(encodeURIComponent(p.data.password)))
    }
  } catch (e) {}

  const res = await companionStore.insertClearbat({
    company_id: c.id,
    name: c.place_name,
    server: c.server_name,
    port: c.port_number || '443',
    login: c.system_admin_name || 'iikoadm',
    password: clearbatPass,
  })

  toast.add({
    severity: res.success ? 'success' : 'warn',
    summary: res.success ? 'ClearBat' : 'Ошибка ClearBat',
    detail: res.message,
    life: 4000,
  })
}

const handleLaunchLicense = async () => {
  const c = company.value
  if (!c) return

  const serverName = (c.server_name || '').trim()
  if (!serverName) {
    toast.add({
      severity: 'warn',
      summary: 'Отсутствует адрес сервера',
      detail: 'Адрес сервера не заполнен. Запрос на обновление лицензии не может быть отправлен.',
      life: 5000,
    })
    return
  }

  if (c.requires_tech_access) {
    techAccessFromForm.value = false
    techAccessActionType.value = 'license'
    showTechAccessModal.value = true
    return
  }

  await executeLaunchLicense()
}

const executeLaunchLicense = async (overrideCreds = null, targetOverride = null) => {
  const c = targetOverride || company.value
  if (!c) return

  let licenseUrl = ''
  let login = c.system_admin_name || 'iikoadm'
  let plainPass = c.system_admin_password || ''

  if (overrideCreds) {
    login = overrideCreds.login
    plainPass = overrideCreds.password
    licenseUrl = buildLicenseUrl({
      server: c.server_name,
      port: c.port_number || '443',
      login,
      password: plainPass,
    })
  } else {
    try {
      const p = await companiesApi.getClearbatParams(c.id)
      licenseUrl = p.data.license_url
      if (p.data && p.data.password) plainPass = p.data.password
    } catch (e) {}
  }

  if (companionStore.isOnline) {
    updatingLicense.value = true
    updatingStatusText.value = 'Запуск ClearBat и подключение к серверу iiko...'
    toast.add({
      severity: 'info',
      summary: 'Обновление лицензии',
      detail: overrideCreds
        ? 'Запрос отправлен в ClearBat с временным тех. доступом. Ожидание ответа сервера iiko...'
        : 'Запрос отправлен в ClearBat. Ожидание ответа сервера iiko...',
      life: 4000,
    })

    try {
      const res = await companionStore.launchLicense({
        company_id: c.id,
        server: c.server_name,
        port: c.port_number || '443',
        login,
        password: plainPass,
        place_name: c.place_name,
        node_type: c.node_type || editForm.value?.node_type || 'RMS',
        licenseUrl,
      })

      const taskId = res?.task_id

      if (taskId) {
        // Запускаем асинхронный опрос (интервал 2.5 сек, до 14 попыток = до 35 сек)
        const pollRes = await companionStore.pollLicenseTaskStatus(taskId, c.id, {
          maxAttempts: 14,
          intervalMs: 2500,
          onAttempt: (attempt, max) => {
            const elapsedSec = (attempt - 1) * 2.5
            if (elapsedSec < 5) {
              updatingStatusText.value = `Запуск ClearBat и подключение к серверу iiko... (${attempt}/${max})`
            } else if (elapsedSec < 15) {
              updatingStatusText.value = `Ожидание формирования лицензий сервером iiko... (${attempt}/${max})`
            } else {
              updatingStatusText.value = `Завершение синхронизации сведений о лицензии... (${attempt}/${max})`
            }
          }
        })

        if (pollRes.success) {
          const wasInactive = !c.status
          let freshCompany = null
          // Если заведение уже существует в базе — перезапрашиваем актуальную запись
          if (c.id) {
            try {
              const compRes = await companiesApi.getCompany(c.id)
              if (compRes.data) {
                freshCompany = compRes.data
                company.value = compRes.data
              }
            } catch (e) {}
          }

          // Синхронизируем открытую форму создания/редактирования (CRM ID, UID, Версия iiko)
          const freshCrmId = String(freshCompany?.crm_id || pollRes.data?.crm_id || '').trim()
          const freshUid = String(freshCompany?.uid || pollRes.data?.uid || '').trim()
          const freshVer = String(freshCompany?.iiko_version || pollRes.data?.iiko_version || '').trim()

          const syncedFormLabels = []
          if (isEditing.value) {
            if (freshCrmId && freshCrmId !== '-' && freshCrmId !== '—' && freshCrmId !== '0') {
              editForm.value.crm_id = freshCrmId
              syncedFormLabels.push(`CRM ID: ${freshCrmId}`)
            }
            if (freshUid && freshUid !== '-' && freshUid !== '—' && freshUid !== '0') {
              editForm.value.uid = freshUid
              syncedFormLabels.push(`UID: ${freshUid}`)
            }
            if (freshVer) {
              editForm.value.iiko_version = freshVer
              syncedFormLabels.push(`Версия: ${freshVer}`)
            }
            if (c.id && wasInactive && freshCompany?.status) {
              editForm.value.status = true
            }
          }

          const isNewVer = pollRes.data?.is_new_version || false
          const currentVer = freshVer || company.value?.iiko_version || ''

          if (isNewVer) {
            toast.add({
              severity: 'warn',
              summary: 'Новая версия iiko!',
              detail: `Версия iiko новая (${currentVer}) — добавлена в справочник дистрибутивов, необходимо заполнить поле со ссылкой!`,
              life: 8000,
            })
          }

          const modCount = pollRes.data?.modules_count || company.value?.license_data?.modules?.length || 0
          const autoActivated = Boolean(c.id && wasInactive && company.value?.status)
          const fieldsSuffix = syncedFormLabels.length ? ` • Обновлено в форме: ${syncedFormLabels.join(', ')}` : ''
          toast.add({
            severity: 'success',
            summary: autoActivated ? 'Лицензия обновлена (Заведение активировано!)' : 'Лицензия обновлена',
            detail: c.id
              ? `Данные лицензии успешно сохранены в базе! Активных модулей: ${modCount}${autoActivated ? ' • Заведение автоматически активировано' : ''}${fieldsSuffix}`
              : `Данные лицензии получены (модулей: ${modCount})${fieldsSuffix}. Сохраните запись, чтобы закрепить данные в базе.`,
            life: 6000,
          })
          if (c.id) {
            emit('updated', company.value)
          }
        } else if (pollRes.error && !pollRes.timeout) {
          // Ошибка сервера (досрочно)
          if (c.id) {
            try {
              const compRes = await companiesApi.get(c.id)
              if (compRes.data) {
                company.value = compRes.data
              }
            } catch (e) {}
          }

          toast.add({
            severity: 'error',
            summary: 'Ошибка сервера iiko',
            detail: pollRes.error,
            life: 6000,
          })
        } else if (pollRes.timeout) {
          toast.add({
            severity: 'warn',
            summary: 'Таймаут ожидания',
            detail: 'Не удалось получить ответ от сервера iiko за 30 секунд. Проверьте запущен ли ClearBat и Companion Helper.',
            life: 6000,
          })
        }
      }
    } catch (err) {
      toast.add({
        severity: 'error',
        summary: 'Ошибка отправки',
        detail: err.message || 'Не удалось отправить команду обновления',
        life: 4000,
      })
    } finally {
      updatingLicense.value = false
      updatingStatusText.value = ''
    }
  } else if (licenseUrl) {
    window.location.href = licenseUrl
    toast.add({
      severity: 'info',
      summary: 'Обновление лицензии',
      detail: 'Запрос на обновление отправлен через протокол clearbat://',
      life: 3000,
    })
  }
}

const handleLicenseReloadFromDb = (freshCompany) => {
  if (freshCompany) {
    company.value = freshCompany
    emit('updated', freshCompany)
  }
}

const openIikoWeb = () => {
  let url = company.value.iiko_web_address || (company.value.server_name ? `https://${company.value.server_name}:443/navigator/index.html#/auth/login` : '')
  if (url && !url.startsWith('http://') && !url.startsWith('https://')) {
    url = `https://${url}`
  }
  if (url) {
    window.open(url, '_blank')
  }
}

const placeNameCopied = ref(false)
let placeNameCopiedTimer = null

const copyToClipboard = async (text, label) => {
  if (!text) return false
  let copied = false
  try {
    if (navigator?.clipboard?.writeText) {
      await navigator.clipboard.writeText(text)
      copied = true
    }
  } catch (e) {
    // Fallback below
  }
  if (!copied) {
    try {
      const textArea = document.createElement('textarea')
      textArea.value = text
      textArea.style.position = 'fixed'
      textArea.style.opacity = '0'
      document.body.appendChild(textArea)
      textArea.focus()
      textArea.select()
      copied = document.execCommand('copy')
      document.body.removeChild(textArea)
    } catch (e) {
      console.error('Copy error:', e)
    }
  }
  if (copied) {
    toast.add({
      severity: 'info',
      summary: 'Скопировано в буфер',
      detail: `${label}: '${text}'`,
      life: 2500,
    })
  }
  return copied
}

const copyPlaceName = async () => {
  if (!company.value?.place_name) return
  const ok = await copyToClipboard(company.value.place_name, 'Название заведения')
  if (ok) {
    placeNameCopied.value = true
    clearTimeout(placeNameCopiedTimer)
    placeNameCopiedTimer = setTimeout(() => {
      placeNameCopied.value = false
    }, 1500)
  }
}

const openServer = async () => {
  if (company.value?.system_admin_password) {
    await copyToClipboard(company.value.system_admin_password, 'Пароль администратора')
  }
  const port = company.value.port_number || '443'
  const url = `https://${company.value.server_name}:${port}/resto`
  window.open(url, '_blank')
  // Re-probe server status in background on click
  checkServerAvailability(company.value, { force: true })
}

const openPartnersPortal = async () => {
  const ppId = extractPartnersPortalId(company.value?.pp_id)
  if (ppId) {
    window.open(getPartnersPortalUrl(ppId), '_blank')
    return
  }
  if (company.value?.uid) {
    await copyToClipboard(company.value.uid, 'UID')
  }
  window.open(getPartnersPortalUrl(''), '_blank')
}

const openBgImage = () => {
  window.open(`https://bg.mevent.kz?text=${company.value.crm_id}`, '_blank')
}

const openVersionSelect = (st) => {
  selectedStationForLaunch.value = st
  showVersionSelectModal.value = true
}

const quickLaunchAnydesk = async (station) => {
  const res = await companionStore.launchAnydesk({
    anydesk_id: station.anydesk_id,
    any_pass: station.any_pass,
  })
  toast.add({
    severity: res.success ? 'success' : 'warn',
    summary: 'AnyDesk',
    detail: res.message,
    life: 3500,
  })
}

const openAddStation = () => {
  selectedStation.value = null
  showStationModal.value = true
}

const openEditStation = (st) => {
  selectedStation.value = st
  showStationModal.value = true
}

const deleteStation = (st) => {
  confirm.require({
    message: `Вы уверены, что хотите удалить подключение '${st.description || st.anydesk_id}'?`,
    header: 'Подтверждение удаления',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'Удалить',
    rejectLabel: 'Отмена',
    acceptClass: 'p-button-danger',
    accept: async () => {
      try {
        await anydeskApi.deleteAnydeskStation(st.id)
        toast.add({ severity: 'success', summary: 'Успешно', detail: 'Подключение AnyDesk удалено', life: 2500 })
        refreshCompany()
      } catch (err) {
        toast.add({ severity: 'error', summary: 'Ошибка', detail: err.message, life: 3000 })
      }
    },
  })
}

const confirmDeleteCompany = () => {
  if (!company.value?.id) return
  confirm.require({
    message: `Вы действительно хотите безвозвратно удалить заведение «${company.value.place_name}»? Все связанные подключения AnyDesk и подключенные услуги также будут удалены.`,
    header: 'Удаление заведения',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'Удалить заведение',
    rejectLabel: 'Отмена',
    acceptClass: 'p-button-danger',
    accept: async () => {
      try {
        await companiesApi.deleteCompany(company.value.id)
        toast.add({
          severity: 'success',
          summary: 'Заведение удалено',
          detail: `Заведение «${company.value.place_name}» успешно удалено`,
          life: 3000,
        })
        visible.value = false
        emit('deleted', company.value.id)
        emit('updated')
      } catch (err) {
        toast.add({
          severity: 'error',
          summary: 'Ошибка удаления',
          detail: err.response?.data?.detail || err.message || 'Не удалось удалить заведение',
          life: 4000,
        })
      }
    },
  })
}

const formatCurrency = (val) => {
  if (val === null || val === undefined || isNaN(val)) return '—'
  return new Intl.NumberFormat('ru-RU').format(Math.round(val)) + ' ₸'
}

const formatDate = (dateStr) => {
  if (!dateStr) return '—'
  const d = new Date(dateStr)
  return d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return '—'
  const d = new Date(dateStr)
  return d.toLocaleDateString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const copyDistributionLink = async (comp) => {
  const link = comp.distribution_link
  if (!link) {
    toast.add({
      severity: 'warn',
      summary: 'Нет ссылки для этой версии',
      detail: `Для версии '${comp.iiko_version || '—'}' нет ссылки на скачивание в реестре дистрибутивов`,
      life: 4000,
    })
    return
  }

  // Follow Form_Company_list.md logic: link & "?=" & server_name
  const server = (comp.server_name || '').trim()
  const copyText = server ? `${link}?=${server}` : link

  try {
    await navigator.clipboard.writeText(copyText)
    toast.add({
      severity: 'success',
      summary: 'Ссылка скопирована',
      detail: `Адрес ссылки: '${copyText}' на скачивание iiko Office скопирован в буфер обмена!`,
      life: 4000,
    })
  } catch (err) {
    const textArea = document.createElement('textarea')
    textArea.value = copyText
    document.body.appendChild(textArea)
    textArea.select()
    document.execCommand('copy')
    document.body.removeChild(textArea)
    toast.add({
      severity: 'success',
      summary: 'Ссылка скопирована',
      detail: `Адрес ссылки: '${copyText}' на скачивание iiko Office скопирован в буфер обмена!`,
      life: 4000,
    })
  }
}

onMounted(() => {
  loadAllOptions()
})
</script>
