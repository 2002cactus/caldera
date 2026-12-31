import asyncio

from app.planners.atomic import LogicalPlanner as AtomicPlanner


class LogicalPlanner(AtomicPlanner):

    def __init__(self, operation, planning_svc, stopping_conditions=(), **kwargs):
        super().__init__(operation, planning_svc, stopping_conditions)
        self.pin_hosts = kwargs.get('pin_hosts', {}) or {}
        self.next_bucket = 'atomic'

    def _host_for(self, ability_id):
        key = str(ability_id)
        return self.pin_hosts.get(key) or self.pin_hosts.get(ability_id)

    async def atomic(self):
        if getattr(self, '_applied', 0) > 60:
            self.next_bucket = None
            return
        links_to_use = []
        waiting = False
        for agent in self.operation.agents:
            try:
                possible = [l for l in await self._get_links(agent=agent)
                            if self._host_for(l.ability.ability_id) in (None, agent.host)]
            except Exception:
                continue
            next_link, is_wait = await self._next_strict_link(agent, possible)
            if next_link:
                links_to_use.append(await self.operation.apply(next_link))
            elif is_wait:
                waiting = True
        if links_to_use:
            self._applied = getattr(self, '_applied', 0) + len(links_to_use)
            await self.operation.wait_for_links_completion(links_to_use)
        elif waiting:
            await asyncio.sleep(15)
        else:
            self.next_bucket = None

    async def _next_strict_link(self, agent, possible):
        abil_id_to_link = {l.ability.ability_id: l for l in possible}
        ran = {l.ability.ability_id for l in self.operation.chain if l.paw == agent.paw}
        data_svc = self.planning_svc.get_service('data_svc')
        for ab_id in self.operation.adversary.atomic_ordering:
            if ab_id in ran:
                continue
            if ab_id in abil_id_to_link:
                return abil_id_to_link[ab_id], False
            abilities = await data_svc.locate('abilities', match=dict(ability_id=ab_id))
            if not abilities:
                continue
            if not abilities[0].find_executors(agent.executors, agent.platform):
                continue
            return None, True
        return None, False
