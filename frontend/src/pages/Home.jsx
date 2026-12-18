import Hero from '../components/home/Hero';
import Stats from '../components/home/Stats';
import FeaturedProjects from '../components/home/FeaturedProjects';
import FeaturedInvestors from '../components/home/FeaturedInvestors';
import HowItWorks from '../components/home/HowItWorks';
import WhyLinkIdea from '../components/home/WhyLinkIdea';
import Benefits from '../components/home/Benefits';
import Articles from '../components/home/Articles';
import FAQ from '../components/home/FAQ';
import FinalCTA from '../components/home/FinalCTA';

export default function Home() {
  return (
    <>
      <Hero />
      <Stats />
      <FeaturedProjects />
      <FeaturedInvestors />
      <HowItWorks />
      <WhyLinkIdea />
      <Benefits />
      <Articles />
      <FAQ />
      <FinalCTA />
    </>
  );
}
