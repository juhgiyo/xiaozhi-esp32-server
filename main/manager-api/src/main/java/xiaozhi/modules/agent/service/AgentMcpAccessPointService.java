package xiaozhi.modules.agent.service;


import java.util.List;

/**
 * Agent MCP access point service
 *
 * @author zjy
 */
public interface AgentMcpAccessPointService {
    /**
     * Get the MCP access point address of an agent
     * @param id Agent ID
     * @return MCP access point address
     */
   String getAgentMcpAccessAddress(String id);

    /**
     * Get the tools available at the MCP access point of an agent
     * @param id Agent ID
     * @return List of tools
     */
   List<String> getAgentMcpToolsList(String id);
}
