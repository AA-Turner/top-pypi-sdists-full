"""Use an operator-prepared Pi runtime while retaining Harbor's agent lifecycle."""

from harbor.agents.installed.pi import Pi


class RuntimePi(Pi):
    async def install(self, environment):
        probe = await environment.exec(
            command="test -x /opt/cosmosforge-pi/bin/node && test -x /opt/cosmosforge-pi/bin/pi")
        if probe.return_code:
            return await super().install(environment)
        # Harbor sources nvm.sh on each Pi invocation. Keep this shim scoped to
        # the agent user's home, without requiring network access during setup.
        await self.exec_as_agent(environment, command=(
            "mkdir -p ~/.nvm && "
            "printf '%s\\n' 'export PATH=/opt/cosmosforge-pi/bin:$PATH' > ~/.nvm/nvm.sh && "
            ". ~/.nvm/nvm.sh && pi --version"))
