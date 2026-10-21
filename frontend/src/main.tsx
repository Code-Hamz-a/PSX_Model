import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { Dashboard } from "./pages/Dashboard";
import { FundamentalAnalysis } from "./pages/Fundamentals";
import { HeatMap } from "./pages/HeatMap";
import { MarketOverview } from "./pages/MarketOverview";
import { Portfolio } from "./pages/Portfolio";
import { Screener } from "./pages/Screener";
import { Sectors } from "./pages/Sectors";
import { TechnicalAnalysis } from "./pages/TechnicalAnalysis";
import { IntradayTrading, MonthlyTrading, YearlyTrading } from "./pages/Trading";
import { ModelPerformance } from "./pages/ModelPerformance";
import { Recommendations } from "./pages/Recommendations";
import { Companies, ComingSoon, Watchlist } from "./pages/Simple";
import { StockDetails } from "./pages/StockDetails";
import "./styles.css";

const queryClient = new QueryClient({ defaultOptions: { queries: { refetchOnWindowFocus: false } } });

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="stocks" element={<StockDetails />} />
            <Route path="stocks/:symbol" element={<StockDetails />} />
            <Route path="recommendations" element={<Recommendations />} />
            <Route path="model" element={<ModelPerformance />} />
            <Route path="watchlist" element={<Watchlist />} />
            <Route path="companies" element={<Companies />} />
            <Route path="market" element={<MarketOverview />} />
            <Route path="screener" element={<Screener />} />
            <Route path="sectors" element={<Sectors />} />
            <Route path="heatmap" element={<HeatMap />} />
            <Route path="technical" element={<TechnicalAnalysis />} />
            <Route path="technical/:symbol" element={<TechnicalAnalysis />} />
            <Route path="portfolio" element={<Portfolio />} />
            <Route path="trading" element={<IntradayTrading />} />
            <Route path="trading/intraday" element={<IntradayTrading />} />
            <Route path="trading/monthly" element={<MonthlyTrading />} />
            <Route path="trading/yearly" element={<YearlyTrading />} />
            <Route path="fundamentals" element={<FundamentalAnalysis />} />
            <Route path="fundamentals/:symbol" element={<FundamentalAnalysis />} />
            <Route path="financials" element={<FundamentalAnalysis initialTab="Financials" base="/financials" />} />
            <Route path="financials/:symbol" element={<FundamentalAnalysis initialTab="Financials" base="/financials" />} />
            <Route path="*" element={<ComingSoon />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
