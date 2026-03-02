import { sql } from "drizzle-orm";
import { pgTable, serial, text, date, time, timestamp, varchar } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod";

export const users = pgTable("users", {
  id: varchar("id").primaryKey().default(sql`gen_random_uuid()`),
  username: text("username").notNull().unique(),
  password: text("password").notNull(),
});

export const insertUserSchema = createInsertSchema(users).pick({
  username: true,
  password: true,
});

export type InsertUser = z.infer<typeof insertUserSchema>;
export type User = typeof users.$inferSelect;



export const hallBookings = pgTable("hall_bookings", {
  id: serial("id").primaryKey(),

  hallName: text("hall_name").notNull(),
  bookedBy: text("booked_by").notNull(),
  purpose: text("purpose").notNull(),

  bookingDate: date("booking_date").notNull(),
  startTime: time("start_time").notNull(),
  endTime: time("end_time").notNull(),

  createdAt: timestamp("created_at").defaultNow()
});

