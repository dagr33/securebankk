export type Currency = "AMD" | "USD" | "EUR";
export type Customer = {
    id: string;
    name: string;
    email: string;
    phone: string;
};
export type Account = {
    id: string;
    customerId: string;
    name: string;
    currency: Currency;
    kind: string;
    balance: number;
    number: string;
    createdAt: string;
};
export type Transaction = {
    id: string;
    accountId: string;
    name: string;
    amount: number;
    currency: Currency;
    category: string;
    type: string;
    note: string;
    createdAt: string;
};
export type Card = {
    id: string;
    accountId: string;
    last4: string;
    frozen: boolean;
    dailyLimit: number;
};
export type Goal = {
    id: string;
    accountId: string;
    name: string;
    target: number;
    icon: string;
    targetDate: string | null;
};
export type BankState = {
    customer: Customer;
    accounts: Account[];
    transactions: Transaction[];
    cards: Card[];
    goals: Goal[];
    persisted: boolean;
    identity: {
        name: string;
        email: string;
    } | null;
    registered: boolean;
};
export const RATES: Record<Currency, number> = { AMD: 1, USD: 389.5, EUR: 421.8 };
export const SYMBOLS: Record<Currency, string> = { AMD: "֏", USD: "$", EUR: "€" };
export const CONTACTS = [
    { id: "SB-DEMO-0001", name: "Անի Սարգսյան", en: "Ani Sargsyan", initials: "AS", color: "peach" },
    { id: "SB-DEMO-0002", name: "Արամ Պետրոսյան", en: "Aram Petrosyan", initials: "AP", color: "blue" },
    { id: "SB-DEMO-0003", name: "Նարե Մանուկյան", en: "Nare Manukyan", initials: "NM", color: "purple" },
];
export function amountToMinor(value: unknown) {
    const s = String(value ?? "").trim();
    if (!/^\d{1,10}(\.\d{1,2})?$/.test(s))
        throw new Error("Enter a valid amount with up to two decimal places.");
    const [whole, dec = ""] = s.split(".");
    const minor = Number(whole) * 100 + Number(dec.padEnd(2, "0"));
    if (!Number.isSafeInteger(minor) || minor <= 0 || minor > 100000000000)
        throw new Error("Amount must be positive and below the transaction limit.");
    return minor;
}
export function money(minor: number, currency: Currency = "AMD", hidden = false) {
    if (hidden)
        return "••••••";
    return new Intl.NumberFormat("en-US", { maximumFractionDigits: currency === "AMD" ? 0 : 2, minimumFractionDigits: currency === "AMD" ? 0 : 2 }).format(minor / 100);
}
export function demoState(): BankState {
    const customer = { id: "SB-1024-5820", name: "Դավիթ Գրիգորյան", email: "davit@example.com", phone: "+374 99 123 456" };
    const now = new Date();
    const at = (days: number) => new Date(now.getTime() - days * 86400000).toISOString();
    const account = (id: string, name: string, currency: Currency, balance: number, kind = "current"): Account => ({ id, customerId: customer.id, name, currency, balance, kind, number: "SB00 " + (currency === "AMD" ? "0210" : "0340") + " 1042 " + (id === "amd" ? "5820" : id === "usd" ? "6641" : id === "eur" ? "9203" : id === "travel" ? "0068" : "0042"), createdAt: at(30) });
    const tx = (id: string, name: string, amount: number, category: string, days: number, type = "payment"): Transaction => ({ id, accountId: "amd", name, amount, currency: "AMD", category, type, note: "", createdAt: at(days) });
    return { customer, accounts: [account("amd", "Հիմնական հաշիվ", "AMD", 185000000), account("usd", "Դոլարային հաշիվ", "USD", 245000), account("eur", "Եվրոյով հաշիվ", "EUR", 120000), account("travel", "Ամառային ճամփորդություն", "AMD", 14500000, "savings"), account("reserve", "Անվտանգության բարձիկ", "AMD", 27000000, "savings")], transactions: [
            tx("t1", "Green Bean", -480000, "food", 0), tx("t2", "Անի Սարգսյան", -2500000, "transfer", 0, "transfer"), tx("t3", "Աշխատավարձ", 75000000, "income", 1, "income"), tx("t4", "Yerevan City", -1825000, "shopping", 2), tx("t5", "Netflix", -499000, "entertainment", 3), tx("t6", "Team Telecom", -650000, "bills", 4), tx("t7", "Արամ Պետրոսյան", 4500000, "transfer", 5, "transfer"), tx("t8", "Ճամփորդության խնայողություն", -3500000, "savings", 6, "savings"), tx("t9", "gg Taxi", -240000, "transport", 7), tx("t10", "Coffee House", -320000, "food", 9), tx("t11", "Zara", -3490000, "shopping", 12), tx("t12", "Աշխատավարձ", 75000000, "income", 29, "income")
        ], cards: [{ id: "card-main", accountId: "amd", last4: "5820", frozen: false, dailyLimit: 50000000 }], goals: [{ id: "goal-travel", accountId: "travel", name: "Ամառային ճամփորդություն", target: 50000000, icon: "travel", targetDate: null }, { id: "goal-reserve", accountId: "reserve", name: "Անվտանգության բարձիկ", target: 100000000, icon: "shield", targetDate: null }], persisted: false, identity: null, registered: false };
}
