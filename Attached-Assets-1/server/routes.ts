import type { Express } from "express";
import { createServer, type Server } from "http";
import { storage } from "./storage";
import os from "os";

function getLanIpv4Address() {
  const interfaces = os.networkInterfaces();
  for (const entries of Object.values(interfaces)) {
    if (!entries) continue;
    for (const entry of entries) {
      if (entry.family === "IPv4" && !entry.internal) {
        return entry.address;
      }
    }
  }
  return null;
}

export async function registerRoutes(
  httpServer: Server,
  app: Express
): Promise<Server> {
  // put application routes here
  // prefix all routes with /api

  // use storage to perform CRUD operations on the storage interface
  // e.g. storage.insertUser(user) or storage.getUserByUsername(username)
  app.get("/api/lan-links", (_req, res) => {
    const ip = getLanIpv4Address();
    const host = ip ?? "localhost";
    res.json({
      ip,
      links: {
        dashboard: `http://${host}:9000`,
        internAllocation: `http://${host}:9001`,
        trainingManagement: `http://${host}:9002`,
        liveboard: `http://${host}:9003`,
      },
    });
  });

  return httpServer;
}
