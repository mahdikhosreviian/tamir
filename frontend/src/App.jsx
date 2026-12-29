import { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import AppLayout from "./components/layout/AppLayout";
import { useAuth } from "./context/AuthContext";

const Landing = lazy(() => import("./pages/Landing"));
const Login = lazy(() => import("./pages/Login"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const MyPanel = lazy(() => import("./pages/MyPanel"));
const CustomerChat = lazy(() => import("./pages/CustomerChat"));
const CustomersPage = lazy(() => import("./pages/staff/Customers"));
const CustomerDetail = lazy(() => import("./pages/staff/CustomerDetail"));
const VehiclesPage = lazy(() => import("./pages/staff/Vehicles"));
const VehicleDetail = lazy(() => import("./pages/staff/VehicleDetail"));
const ReceptionsPage = lazy(() => import("./pages/staff/Receptions"));
const ReceptionDetail = lazy(() => import("./pages/staff/ReceptionDetail"));
const RepairsPage = lazy(() => import("./pages/staff/Repairs"));
const RepairDetail = lazy(() => import("./pages/staff/RepairDetail"));
const AppointmentsPage = lazy(() => import("./pages/staff/Appointments"));
const AppointmentDetail = lazy(() => import("./pages/staff/AppointmentDetail"));
const PartsPage = lazy(() => import("./pages/staff/Parts"));
const CategoriesPage = lazy(() => import("./pages/staff/Stock").then((m) => ({ default: m.CategoriesPage })));
const SuppliersPage = lazy(() => import("./pages/staff/Stock").then((m) => ({ default: m.SuppliersPage })));
const TransactionsPage = lazy(() => import("./pages/staff/Stock").then((m) => ({ default: m.TransactionsPage })));
const PriceHistoryPage = lazy(() => import("./pages/staff/Stock").then((m) => ({ default: m.PriceHistoryPage })));
const PurchasesPage = lazy(() => import("./pages/staff/Purchases"));
const PurchaseDetail = lazy(() => import("./pages/staff/PurchaseDetail"));
const InvoicesPage = lazy(() => import("./pages/staff/Invoices"));
const DebtsPage = lazy(() => import("./pages/staff/Invoices").then((m) => ({ default: m.DebtsPage })));
const InvoiceDetail = lazy(() => import("./pages/staff/InvoiceDetail"));
const PaymentsPage = lazy(() => import("./pages/staff/Finance").then((m) => ({ default: m.PaymentsPage })));
const ExpensesPage = lazy(() => import("./pages/staff/Finance").then((m) => ({ default: m.ExpensesPage })));
const ReportsPage = lazy(() => import("./pages/staff/Reports"));
const TradeListsPage = lazy(() => import("./pages/staff/TradeLists"));
const TradeListDetail = lazy(() => import("./pages/staff/TradeListDetail"));
const LoyaltyPage = lazy(() => import("./pages/staff/Engagement").then((m) => ({ default: m.LoyaltyPage })));
const ReferralsPage = lazy(() => import("./pages/staff/Engagement").then((m) => ({ default: m.ReferralsPage })));
const SegmentsPage = lazy(() => import("./pages/staff/Segments"));
const SegmentDetail = lazy(() => import("./pages/staff/SegmentDetail"));
const CampaignsPage = lazy(() => import("./pages/staff/Campaigns"));
const CampaignDetail = lazy(() => import("./pages/staff/CampaignDetail"));
const NotificationsPage = lazy(() => import("./pages/staff/Comms").then((m) => ({ default: m.NotificationsPage })));
const RemindersPage = lazy(() => import("./pages/staff/Comms").then((m) => ({ default: m.RemindersPage })));
const MessagesPage = lazy(() => import("./pages/staff/Comms").then((m) => ({ default: m.MessagesPage })));
const AiConsole = lazy(() => import("./pages/staff/AiConsole"));
const UsersPage = lazy(() => import("./pages/staff/System").then((m) => ({ default: m.UsersPage })));
const AuditPage = lazy(() => import("./pages/staff/System").then((m) => ({ default: m.AuditPage })));
const ShopPage = lazy(() => import("./pages/staff/System").then((m) => ({ default: m.ShopPage })));
const ProvidersPage = lazy(() => import("./pages/staff/System").then((m) => ({ default: m.ProvidersPage })));
const QrPage = lazy(() => import("./pages/staff/Shop").then((m) => ({ default: m.QrPage })));
const DeliveryPage = lazy(() => import("./pages/staff/Shop").then((m) => ({ default: m.DeliveryPage })));

function PageFallback() {
  return <div className="loading">در حال بارگذاری...</div>;
}

// Tamir roles (backend accounts): owner / apprentice / customer
const STAFF_ROLES = ["owner", "apprentice"];
const OWNER_ROLES = ["owner"];
const CUSTOMER_ROLES = ["customer"];

function ProtectedRoute({ children, allowedRoles = [] }) {
  const { isAuthenticated, loading, userType } = useAuth();
  if (loading) return <div className="loading">در حال بارگذاری...</div>;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (allowedRoles.length > 0 && !allowedRoles.includes(userType)) {
    return <Navigate to={dashboardPathFor(userType)} replace />;
  }
  return children;
}

function ProtectedLayout({ children, allowedRoles = [] }) {
  return (
    <ProtectedRoute allowedRoles={allowedRoles}>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

function dashboardPathFor(userType) {
  if (userType === "customer") return "/my";
  return "/dashboard";
}

const R = (path, Component, allowedRoles) => (
  <Route
    key={path}
    path={path}
    element={
      <ProtectedLayout allowedRoles={allowedRoles}>
        <Component />
      </ProtectedLayout>
    }
  />
);

export default function App() {
  return (
    <Suspense fallback={<PageFallback />}>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        {R("/dashboard", Dashboard, STAFF_ROLES)}
        {R("/my", MyPanel, CUSTOMER_ROLES)}
        {R("/chat", CustomerChat, CUSTOMER_ROLES)}
        {R("/customers", CustomersPage, OWNER_ROLES)}
        {R("/customers/:id", CustomerDetail, OWNER_ROLES)}
        {R("/vehicles", VehiclesPage, STAFF_ROLES)}
        {R("/vehicles/:id", VehicleDetail, STAFF_ROLES)}
        {R("/receptions", ReceptionsPage, STAFF_ROLES)}
        {R("/receptions/:id", ReceptionDetail, STAFF_ROLES)}
        {R("/repairs", RepairsPage, STAFF_ROLES)}
        {R("/repairs/:id", RepairDetail, STAFF_ROLES)}
        {R("/delivery", DeliveryPage, OWNER_ROLES)}
        {R("/appointments", AppointmentsPage, STAFF_ROLES)}
        {R("/appointments/:id", AppointmentDetail, STAFF_ROLES)}
        {R("/parts", PartsPage, STAFF_ROLES)}
        {R("/categories", CategoriesPage, OWNER_ROLES)}
        {R("/suppliers", SuppliersPage, OWNER_ROLES)}
        {R("/purchases", PurchasesPage, OWNER_ROLES)}
        {R("/purchases/:id", PurchaseDetail, OWNER_ROLES)}
        {R("/transactions", TransactionsPage, STAFF_ROLES)}
        {R("/price-history", PriceHistoryPage, OWNER_ROLES)}
        {R("/invoices", InvoicesPage, OWNER_ROLES)}
        {R("/invoices/:id", InvoiceDetail, OWNER_ROLES)}
        {R("/payments", PaymentsPage, OWNER_ROLES)}
        {R("/debts", DebtsPage, OWNER_ROLES)}
        {R("/expenses", ExpensesPage, OWNER_ROLES)}
        {R("/reports", ReportsPage, OWNER_ROLES)}
        {R("/trade-lists", TradeListsPage, OWNER_ROLES)}
        {R("/trade-lists/:id", TradeListDetail, OWNER_ROLES)}
        {R("/loyalty", LoyaltyPage, OWNER_ROLES)}
        {R("/referrals", ReferralsPage, OWNER_ROLES)}
        {R("/segments", SegmentsPage, OWNER_ROLES)}
        {R("/segments/:id", SegmentDetail, OWNER_ROLES)}
        {R("/campaigns", CampaignsPage, OWNER_ROLES)}
        {R("/campaigns/:id", CampaignDetail, OWNER_ROLES)}
        {R("/notifications", NotificationsPage, STAFF_ROLES)}
        {R("/reminders", RemindersPage, STAFF_ROLES)}
        {R("/messages", MessagesPage, OWNER_ROLES)}
        {R("/ai", AiConsole, STAFF_ROLES)}
        {R("/users", UsersPage, OWNER_ROLES)}
        {R("/audit", AuditPage, OWNER_ROLES)}
        {R("/settings", ShopPage, OWNER_ROLES)}
        {R("/providers", ProvidersPage, OWNER_ROLES)}
        {R("/qr", QrPage, STAFF_ROLES)}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}

export { dashboardPathFor, STAFF_ROLES };
