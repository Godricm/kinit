import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import type { App } from 'vue'
import { Layout } from '@/utils/routerHelper'
import { useI18n } from '@/hooks/web/useI18n'

const { t } = useI18n()

export const constantRouterMap: AppRouteRecordRaw[] = [
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard/analysis',
    name: 'Root',
    meta: {
      hidden: true
    },
    children: [
      {
        path: 'home',
        name: 'Home',
        component: () => import('@/views/Home/Home.vue'),
        meta: {
          affix: false,
          alwaysShow: true,
          breadcrumb: true,
          canTo: true,
          hidden: true,
          noCache: true,
          noTagsView: false,
          title: '个人主页'
        }
      }
    ]
  },
  {
    path: '/redirect',
    component: Layout,
    name: 'Redirect',
    children: [
      {
        path: '/redirect/:path(.*)',
        name: 'Redirect',
        component: () => import('@/views/Redirect/Redirect.vue'),
        meta: {}
      }
    ],
    meta: {
      hidden: true,
      noTagsView: true
    }
  },
  {
    path: '/login',
    component: () => import('@/views/Login/Login.vue'),
    name: 'Login',
    meta: {
      hidden: true,
      title: t('router.login'),
      noTagsView: true
    }
  },
  {
    path: '/reset/password',
    component: () => import('@/views/Reset/Reset.vue'),
    name: 'ResetPassword',
    meta: {
      hidden: true,
      title: '重置密码',
      noTagsView: true
    }
  },
  {
    path: '/docs',
    name: 'Docs',
    meta: {
      hidden: true,
      title: '在线文档',
      noTagsView: true
    },
    children: [
      {
        path: 'privacy',
        name: 'Privacy',
        component: () => import('@/views/Vadmin/Docs/Privacy.vue'),
        meta: {
          hidden: true,
          title: '隐私政策',
          noTagsView: true
        }
      },
      {
        path: 'agreement',
        name: 'Agreement',
        component: () => import('@/views/Vadmin/Docs/Agreement.vue'),
        meta: {
          hidden: true,
          title: '用户协议',
          noTagsView: true
        }
      }
    ]
  },
  {
    path: '/404',
    component: () => import('@/views/Error/404.vue'),
    name: 'NoFind',
    meta: {
      hidden: true,
      title: '404',
      noTagsView: true
    }
  },
  // LLM 应用相关路由
  {
    path: '/llm',
    component: Layout,
    name: 'LLM',
    meta: {
      hidden: true
    },
    children: [
      {
        path: 'apps',
        name: 'LLMApps',
        component: () => import('@/views/LLM/Apps/AppList.vue'),
        meta: {
          title: '我的应用',
          noCache: true,
          noTagsView: false
        }
      },
      {
        path: 'app/create',
        name: 'AppCreate',
        component: () => import('@/views/LLM/App/Detail.vue'),
        meta: {
          title: '新建应用',
          noCache: true,
          noTagsView: false,
          hidden: true
        }
      },
      {
        path: 'app/:id/edit',
        name: 'AppEdit',
        component: () => import('@/views/LLM/App/Detail.vue'),
        meta: {
          title: '编辑应用',
          noCache: true,
          noTagsView: false,
          hidden: true
        }
      },
      {
        path: 'apps/:appId/chat',
        name: 'ChatApp',
        component: () => import('@/views/LLM/Chat/ChatApp.vue'),
        meta: {
          title: '对话',
          noCache: true,
          noTagsView: false,
          hidden: true
        }
      },
      {
        path: 'apps/:appId/chat/:conversationId',
        name: 'ChatConversation',
        component: () => import('@/views/LLM/Chat/ChatApp.vue'),
        meta: {
          title: '对话',
          noCache: true,
          noTagsView: false,
          hidden: true
        }
      },
      {
        path: 'provider',
        name: 'LLMProvider',
        component: () => import('@/views/LLM/Provider/Provider.vue'),
        meta: {
          title: '模型提供商',
          noCache: true,
          noTagsView: false
        }
      },
      {
        path: 'prompt',
        name: 'LLMPrompt',
        component: () => import('@/views/LLM/Prompt/Prompt.vue'),
        meta: {
          title: 'Prompt IDE',
          noCache: true,
          noTagsView: false
        }
      },
      {
        path: 'tool',
        name: 'LLMTool',
        component: () => import('@/views/LLM/Tool/Tool.vue'),
        meta: {
          title: '工具管理',
          noCache: true,
          noTagsView: false
        }
      }
    ]
  },
  // RAG 知识库相关路由
  {
    path: '/rag',
    component: Layout,
    name: 'RAG',
    meta: {
      hidden: true
    },
    children: [
      {
        path: 'datasets',
        name: 'RAGDatasets',
        component: () => import('@/views/RAG/Dataset/Dataset.vue'),
        meta: {
          title: '知识库管理',
          noCache: true,
          noTagsView: false
        }
      }
    ]
  },
  // 工作流相关路由
  {
    path: '/workflow',
    component: Layout,
    name: 'Workflow',
    meta: {
      hidden: true
    },
    children: [
      {
        path: '',
        name: 'WorkflowList',
        component: () => import('@/views/Workflow/WorkflowList.vue'),
        meta: {
          title: '工作流',
          noCache: true,
          noTagsView: false
        }
      },
      {
        path: ':workflowId/edit',
        name: 'WorkflowEditor',
        component: () => import('@/views/Workflow/WorkflowEditor.vue'),
        meta: {
          title: '编辑工作流',
          noCache: true,
          noTagsView: false,
          hidden: true
        }
      },
      {
        path: 'run/:runId',
        name: 'WorkflowRun',
        component: () => import('@/views/Workflow/WorkflowRun.vue'),
        meta: {
          title: '运行工作流',
          noCache: true,
          noTagsView: false,
          hidden: true
        }
      },
      {
        path: 'create',
        name: 'WorkflowCreate',
        component: () => import('@/views/Workflow/WorkflowEditor.vue'),
        meta: {
          title: '新建工作流',
          noCache: true,
          noTagsView: false,
          hidden: true
        }
      },
      {
        path: 'templates',
        name: 'TemplateMarket',
        component: () => import('@/views/Workflow/TemplateMarket.vue'),
        meta: {
          title: '模板市场',
          noCache: true,
          noTagsView: false
        }
      }
    ]
  }
]

export const asyncRouterMap: AppRouteRecordRaw[] = [
  {
    path: '/dashboard',
    component: Layout,
    redirect: '/dashboard/workplace',
    name: 'Dashboard',
    meta: {
      title: t('router.dashboard'),
      icon: 'ant-design:dashboard-filled',
      alwaysShow: true
    },
    children: [
      {
        path: 'workplace',
        component: () => import('@/views/Dashboard/Workplace.vue'),
        name: 'Workplace',
        meta: {
          title: t('router.workplace'),
          noCache: true
        }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  strict: true,
  routes: constantRouterMap as RouteRecordRaw[],
  scrollBehavior: () => ({ left: 0, top: 0 })
})

export const resetRouter = (): void => {
  const resetWhiteNameList = [
    'Login',
    'NoFind',
    'Root',
    'ResetPassword',
    'Redirect',
    'Home',
    'Docs',
    'Privacy',
    'Agreement'
  ]
  router.getRoutes().forEach((route) => {
    const { name } = route
    if (name && !resetWhiteNameList.includes(name as string)) {
      router.hasRoute(name) && router.removeRoute(name)
    }
  })
}

// 判断是否已经有某个路径的路由配置
export const hasRoute = (path: string): boolean => {
  const resolvedRoute = router.resolve(path)
  return resolvedRoute.matched.length > 0
}

export const setupRouter = (app: App<Element>) => {
  app.use(router)
}

export default router
