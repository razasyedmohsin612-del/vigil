import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ProtectedRoute } from '../components/ProtectedRoute'
import { AuthProvider } from '../features/auth/AuthContext'
import { ThemeProvider } from '../features/theme/ThemeContext'
import { CommandLayout } from '../layouts/CommandLayout'
import { AdminPage } from '../pages/AdminPage'
import { CopilotPage } from '../pages/CopilotPage'
import { EmployeePage } from '../pages/EmployeePage'
import { EndpointsPage } from '../pages/EndpointsPage'
import { HomePage } from '../pages/HomePage'
import { IncidentsPage } from '../pages/IncidentsPage'
import { LoginPage } from '../pages/LoginPage'
import { OverviewPage } from '../pages/OverviewPage'
import { PqcPage } from '../pages/PqcPage'
import { ReportsPage } from '../pages/ReportsPage'

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/login.html" element={<Navigate to="/login" replace />} />
      <Route path="/dashboard.html" element={<Navigate to="/app/overview" replace />} />

      <Route
        path="/app"
        element={
          <ProtectedRoute>
            <CommandLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="overview" replace />} />
        <Route
          path="overview"
          element={
            <ProtectedRoute allowedRoles={['administrator', 'security_analyst']}>
              <OverviewPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="incidents"
          element={
            <ProtectedRoute allowedRoles={['administrator', 'security_analyst']}>
              <IncidentsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="endpoints"
          element={
            <ProtectedRoute allowedRoles={['administrator', 'security_analyst']}>
              <EndpointsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="copilot"
          element={
            <ProtectedRoute allowedRoles={['administrator', 'security_analyst']}>
              <CopilotPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="pqc"
          element={
            <ProtectedRoute allowedRoles={['administrator', 'security_analyst']}>
              <PqcPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="reports"
          element={
            <ProtectedRoute allowedRoles={['administrator', 'security_analyst']}>
              <ReportsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="admin"
          element={
            <ProtectedRoute allowedRoles={['administrator']}>
              <AdminPage />
            </ProtectedRoute>
          }
        />
        <Route path="employee" element={<EmployeePage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </BrowserRouter>
    </ThemeProvider>
  )
}
